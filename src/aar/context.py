"""Opt-in local context for trusted Python sessions.

The host chooses a dedicated SQLite file. Names are immutable while retained.
Only explicitly expiring entries can be collected. Neither the operation journal
nor the IPython namespace is part of this store.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sqlite3
import stat
import time
import zlib
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any

from aar.canonical import canonical_json_bytes

_APPLICATION_ID = 0x41415243  # AARC
_BLOCK = 16_384  # Unicode code points, so a slice never splits a UTF-8 sequence.


class ContextCapacityError(ValueError):
    """The write would exceed the store's retained data or name limit."""


def _expiry(ttl_seconds: int | None, now: int) -> int | None:
    if ttl_seconds is None:
        return None
    if type(ttl_seconds) is not int or not 0 < ttl_seconds <= 2**31 - 1:
        raise ValueError("ttl_seconds must be a positive 32-bit integer")
    return now + ttl_seconds


def _digest(kind: str, text: str) -> tuple[str, int]:
    digest = hashlib.sha256(kind.encode() + b"\0")
    size = 0
    for start in range(0, len(text), _BLOCK):
        raw = text[start : start + _BLOCK].encode()
        digest.update(raw)
        size += len(raw)
    return "sha256:" + digest.hexdigest(), size


class ContextStore:
    """A local store with a durable quota on unique, uncompressed UTF-8 payloads.

    Use put() for text or portable JSON, slice() for bounded text reads and
    get() for deliberate full retrieval. Pass a digest to bind a read to a
    particular version. No background service or implicit retention policy.
    """

    def __init__(self, path: str | Path, *, max_bytes: int | None = None, create: bool = True):
        self.path = Path(path).resolve()
        if type(create) is not bool:
            raise ValueError("create must be boolean")
        if max_bytes is not None and (type(max_bytes) is not int or not 0 < max_bytes < 2**63):
            raise ValueError("expected a positive byte limit")
        with self._open(create=create) as db:
            if db.execute("PRAGMA application_id").fetchone()[0] == 0:
                if db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone():
                    raise ValueError("refusing to initialize an unrelated database")
                db.execute(f"PRAGMA application_id={_APPLICATION_ID}")
                db.execute("CREATE TABLE settings (max_bytes INTEGER NOT NULL)")
                db.execute("INSERT INTO settings VALUES (?)", (max_bytes or 64 * 1024**2,))
                db.execute(
                    "CREATE TABLE objects (digest TEXT PRIMARY KEY, kind TEXT NOT NULL, "
                    "size INTEGER NOT NULL, characters INTEGER NOT NULL)"
                )
                db.execute(
                    "CREATE TABLE blocks (digest TEXT REFERENCES objects ON DELETE CASCADE, "
                    "ordinal INTEGER, data BLOB NOT NULL, checksum BLOB NOT NULL, "
                    "PRIMARY KEY (digest, ordinal)) WITHOUT ROWID"
                )
                db.execute(
                    "CREATE TABLE names (name TEXT PRIMARY KEY, digest TEXT NOT NULL "
                    "REFERENCES objects, expires INTEGER)"
                )
            settings = db.execute("SELECT max_bytes FROM settings LIMIT 2").fetchall()
            if len(settings) != 1 or type(settings[0][0]) is not int or settings[0][0] <= 0:
                raise ValueError("invalid context quota")
            self.max_bytes = settings[0][0]
            if max_bytes is not None and max_bytes != self.max_bytes:
                raise ValueError("existing context quota differs from requested quota")

    @classmethod
    def for_project(cls, project: str | Path, *, max_bytes: int | None = None) -> ContextStore:
        """Recall a project's store under the host's private data directory."""
        base = os.environ.get("AAR_CONTEXT_ROOT")
        if not base or not Path(base).is_absolute():
            raise ValueError("the host must provide an absolute AAR_CONTEXT_ROOT")
        path = Path(project)
        if not path.is_absolute() or not path.is_dir():
            raise ValueError("expected an existing absolute project directory")
        identity = os.path.normcase(os.fspath(path.resolve(strict=True)))
        key = hashlib.sha256(identity.encode("utf-8")).hexdigest()
        root = Path(base).resolve()
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        database = root / f"{key}.sqlite3"
        if database.is_symlink() or database.resolve() != database:
            raise ValueError("unexpected project context link")
        if database.exists():
            _check_project_file(database)
        return cls(database, max_bytes=max_bytes)

    @contextmanager
    def _open(self, *, create: bool = False, write: bool = False) -> Iterator[sqlite3.Connection]:
        mode = "rwc" if create else ("rw" if write else "ro")
        with closing(sqlite3.connect(f"{self.path.as_uri()}?mode={mode}", uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            if create and db.execute("PRAGMA page_count").fetchone()[0] == 0:
                db.execute("PRAGMA auto_vacuum=FULL")
            with db:
                db.execute("BEGIN IMMEDIATE" if create or write else "BEGIN")
                app_id = db.execute("PRAGMA application_id").fetchone()[0]
                if app_id != _APPLICATION_ID and not (create and app_id == 0):
                    raise ValueError("expected a dedicated AAR context database")
                yield db

    @staticmethod
    def _sweep(db: sqlite3.Connection, now: int) -> None:
        db.execute("DELETE FROM names WHERE expires <= ?", (now,))
        db.execute("DELETE FROM objects WHERE digest NOT IN (SELECT digest FROM names)")

    def put(self, name: str, value: Any, *, ttl_seconds: int | None = None) -> str:
        """Pin by default. An explicit lifetime makes this name disposable."""
        if not isinstance(name, str) or not 0 < len(name) <= 128 or "\0" in name:
            raise ValueError("expected a name of 1 to 128 characters")
        if isinstance(value, str):
            kind, text = "text", value
        else:
            kind, text = "json", canonical_json_bytes(value).decode()
        digest, size = _digest(kind, text)
        with self._open(write=True) as db:
            now = int(time.time())
            expires = _expiry(ttl_seconds, now)
            self._sweep(db, now)
            prior = db.execute("SELECT digest, expires FROM names WHERE name=?", (name,)).fetchone()
            if prior:
                if prior["digest"] != digest or (expires is None) != (prior["expires"] is None):
                    raise ValueError("name already bound; use a new name or set_retention()")
                return digest
            if db.execute("SELECT COUNT(*) FROM names").fetchone()[0] >= 1024:
                raise ContextCapacityError("context name quota exhausted")
            if not db.execute("SELECT 1 FROM objects WHERE digest=?", (digest,)).fetchone():
                used = db.execute("SELECT COALESCE(SUM(size), 0) FROM objects").fetchone()[0]
                limit = db.execute("SELECT max_bytes FROM settings").fetchone()[0]
                if used + size > limit:
                    raise ContextCapacityError("context byte quota exhausted")
                db.execute("INSERT INTO objects VALUES (?,?,?,?)", (digest, kind, size, len(text)))
                for start in range(0, len(text), _BLOCK):
                    raw = text[start : start + _BLOCK].encode()
                    db.execute(
                        "INSERT INTO blocks VALUES (?,?,?,?)",
                        (digest, start // _BLOCK, zlib.compress(raw), hashlib.sha256(raw).digest()),
                    )
            db.execute("INSERT INTO names VALUES (?,?,?)", (name, digest, expires))
        return digest

    @staticmethod
    def _lookup(db: sqlite3.Connection, name: str, digest: str | None) -> sqlite3.Row:
        row = db.execute(
            "SELECT * FROM names JOIN objects USING(digest) WHERE name=?", (name,)
        ).fetchone()
        if row is None:
            raise KeyError(name)
        if digest is not None and digest != row["digest"]:
            raise ValueError("context digest has changed")
        return row

    def set_retention(self, name: str, digest: str, *, ttl_seconds: int | None) -> None:
        """Change only the specified binding. None pins it, including during a GC preview."""
        if not digest:
            raise ValueError("a retention change requires the expected digest")
        with self._open(write=True) as db:
            self._lookup(db, name, digest)
            db.execute(
                "UPDATE names SET expires=? WHERE name=?",
                (_expiry(ttl_seconds, int(time.time())), name),
            )

    @staticmethod
    def _read(db: sqlite3.Connection, row: sqlite3.Row, start: int, stop: int) -> str:
        stop = min(stop, row["characters"])
        if start >= stop:
            return ""
        first, last = start // _BLOCK, (stop - 1) // _BLOCK
        parts = []
        for block in db.execute(
            "SELECT ordinal, data, checksum FROM blocks WHERE digest=? AND ordinal BETWEEN ? AND ? "
            "ORDER BY ordinal",
            (row["digest"], first, last),
        ):
            if block["ordinal"] != first + len(parts):
                raise ValueError("missing context block")
            inflater = zlib.decompressobj()
            try:
                raw = inflater.decompress(block["data"], 4 * _BLOCK + 1)
            except zlib.error as error:
                raise ValueError("damaged context block") from error
            if (
                not inflater.eof
                or inflater.unused_data
                or len(raw) > 4 * _BLOCK
                or hashlib.sha256(raw).digest() != block["checksum"]
            ):
                raise ValueError("damaged context block")
            text = raw.decode()
            if len(text) != min(_BLOCK, row["characters"] - block["ordinal"] * _BLOCK):
                raise ValueError("context block length mismatch")
            parts.append(text)
        if len(parts) != last - first + 1:
            raise ValueError("missing context block")
        return "".join(parts)[start % _BLOCK : stop - first * _BLOCK]

    def find(self, name: str, needle: str, start: int = 0, *, digest: str | None = None) -> int:
        """Return the first character offset or -1, including cross-block matches."""
        if not isinstance(needle, str) or not 1 <= len(needle) <= _BLOCK:
            raise ValueError("expected 1 to 16384 search characters")
        if type(start) is not int or start < 0:
            raise ValueError("expected a nonnegative start offset")
        with self._open() as db:
            row = self._lookup(db, name, digest)
            tail = ""
            while start < row["characters"]:
                stop = (start // _BLOCK + 1) * _BLOCK
                window = tail + self._read(db, row, start, stop)
                offset = window.find(needle)
                if offset >= 0:
                    return start - len(tail) + offset
                tail = window[1 - len(needle) :] if len(needle) > 1 else ""
                start = stop
        return -1

    def slice(self, name: str, start: int, stop: int, *, digest: str | None = None) -> str:
        """Read [start, stop) without inflating the whole text or serialized JSON."""
        if type(start) is not int or type(stop) is not int or not 0 <= start <= stop:
            raise ValueError("expected nonnegative, ordered integer offsets")
        if stop - start > 65_536:
            raise ValueError("limit each slice to 65536 characters")
        with self._open() as db:
            return self._read(db, self._lookup(db, name, digest), start, stop)

    def get(self, name: str, *, digest: str | None = None) -> Any:
        with self._open() as db:
            row = self._lookup(db, name, digest)
            text = self._read(db, row, 0, row["characters"])
            if _digest(row["kind"], text) != (row["digest"], row["size"]):
                raise ValueError("context payload digest mismatch")
            return text if row["kind"] == "text" else json.loads(text)

    def inventory(self) -> list[dict[str, Any]]:
        """Return name, digest, kind, size, characters and expiry without loading any values."""
        with self._open() as db:
            return [
                dict(r)
                for r in db.execute("SELECT * FROM names JOIN objects USING(digest) ORDER BY name")
            ]

    def collect(self, *, apply: bool = False) -> dict[str, Any]:
        """Preview by default. Recheck expiry and aliases in the write transaction."""
        if type(apply) is not bool:
            raise ValueError("apply must be boolean")
        with self._open(write=apply) as db:
            now = int(time.time())
            expired = [
                r[0]
                for r in db.execute(
                    "SELECT name FROM names WHERE expires <= ? ORDER BY name", (now,)
                )
            ]
            unreferenced = db.execute(
                "SELECT COALESCE(SUM(size),0) FROM objects WHERE digest NOT IN "
                "(SELECT digest FROM names WHERE expires IS NULL OR expires > ?)",
                (now,),
            ).fetchone()[0]
            if apply:
                self._sweep(db, now)
            logical = db.execute("SELECT COALESCE(SUM(size),0) FROM objects").fetchone()[0]
            compressed = db.execute("SELECT COALESCE(SUM(length(data)),0) FROM blocks").fetchone()[
                0
            ]
        return {
            "expired_names": expired,
            "collectible_bytes_before": unreferenced,
            "logical_bytes": logical,
            "compressed_bytes": compressed,
            "database_bytes": self.path.stat().st_size,
            "max_bytes": self.max_bytes,
            "applied": apply,
        }


def _check_project_file(path: Path) -> None:
    info = path.lstat()
    if (
        not stat.S_ISREG(info.st_mode)
        or info.st_nlink != 1
        or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        or path.resolve(strict=True) != path
    ):
        raise ValueError("expected a regular project context file")


def collect_projects(root: Path, *, apply: bool = False) -> dict[str, Any]:
    """Inspect a trusted private context root, including projects no longer open.

    Do not walk subdirectories, initialize databases, or include paths, names or
    payloads in the summary. Each eligible project commits independently.
    """
    if type(apply) is not bool:
        raise ValueError("apply must be boolean")
    if not root.is_absolute() or not root.is_dir() or root.resolve(strict=True) != root:
        raise ValueError("use the absolute, resolved path of the private context directory")
    stores = skipped = expired = collectible = logical = database = 0
    for entry in root.iterdir():
        if not re.fullmatch(r"[0-9a-f]{64}\.sqlite3", entry.name):
            continue
        try:
            _check_project_file(entry)
            store = ContextStore(entry, create=False)
            report = store.collect()
            if apply and report["expired_names"]:
                _check_project_file(entry)
                report = store.collect(apply=True)
        except (OSError, sqlite3.Error, ValueError):
            skipped += 1
            continue
        stores += 1
        expired += len(report["expired_names"])
        collectible += report["collectible_bytes_before"]
        logical += report["logical_bytes"]
        database += report["database_bytes"]
    return {
        "mode": "apply" if apply else "preview",
        "stores": stores,
        "skipped": skipped,
        "expired_names": expired,
        "collectible_bytes_before": collectible,
        "logical_bytes": logical,
        "database_bytes": database,
    }
