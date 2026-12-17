"""Context retention, bounded recall, and selective IPython memory release."""

from __future__ import annotations

import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from aar.admin import main as admin
from aar.context import ContextCapacityError, ContextStore, collect_projects
from aar.runtime.ipython_backend import SupervisedIPythonWorkspaceBackend
from aar.runtime.programming import (
    PlainPythonWorkspaceBackend,
    _portable_value,
    _PortableValueError,
)
from aar.runtime.workspace_models import WorkspaceCheckpointPolicy, WorkspaceProgramSpec
from aar.schemas import OperationRef, SessionRef, WorkspaceRef


def test_project_context_requires_a_host_root_and_resumes_only_the_chosen_project(
    tmp_path, monkeypatch
):
    first, second = tmp_path / "first", tmp_path / "second"
    first.mkdir()
    second.mkdir()
    monkeypatch.delenv("AAR_CONTEXT_ROOT", raising=False)
    with pytest.raises(ValueError, match="host"):
        ContextStore.for_project(first)
    root = tmp_path / "host" / "contexts"
    monkeypatch.setenv("AAR_CONTEXT_ROOT", str(root))
    with pytest.raises(ValueError, match="absolute project"):
        ContextStore.for_project(".")
    store = ContextStore.for_project(first, max_bytes=8192)
    ref = store.put("result", "saved")
    assert store.path.parent == root
    assert list(first.iterdir()) == []
    other = ContextStore.for_project(second)
    assert other.inventory() == []
    other.put("result", "separate")
    resumed = ContextStore.for_project(second / ".." / "first")
    assert resumed.get("result", digest=ref) == "saved"
    assert resumed.max_bytes == 8192


def test_idle_projects_gc_only_expires_unpinned_names_in_managed_files(
    tmp_path, monkeypatch, capsys
):
    root = tmp_path / "contexts"
    monkeypatch.setenv("AAR_CONTEXT_ROOT", str(root))
    now = 2_000_000_000
    monkeypatch.setattr("aar.context.time.time", lambda: now)
    first = ContextStore.for_project(tmp_path)
    second = ContextStore.for_project(root)
    ref = first.put("pin", "shared")
    first.put("scratch-secret", "shared", ttl_seconds=1)
    second.put("temporary", "abc", ttl_seconds=1)
    other = ContextStore(root / "custom.sqlite3")
    other.put("unmanaged", "keep", ttl_seconds=1)
    nested = root / "nested"
    nested.mkdir()
    deep = ContextStore(nested / ("a" * 64 + ".sqlite3"))
    deep.put("deep", "untouched", ttl_seconds=1)
    journal = root / "reference.sqlite3"
    journal.write_bytes(b"unrelated state")
    now += 2
    argv = ["context", "gc", "--root", str(root)]
    assert admin(argv) == 0
    preview = capsys.readouterr().out
    assert "scratch-secret" not in preview and "shared" not in preview
    summary = json.loads(preview)
    assert summary["mode"] == "preview"
    assert summary["expired_names"] == summary["stores"] == 2
    assert summary["logical_bytes"] == 9 and summary["collectible_bytes_before"] == 3
    with pytest.raises(SystemExit):
        admin([*argv, "--ap"])
    assert second.get("temporary") == "abc"
    assert admin([*argv, "--apply"]) == 0
    applied = json.loads(capsys.readouterr().out)
    assert applied["mode"] == "apply" and applied["logical_bytes"] == 6
    assert applied["expired_names"] == 2 and applied["collectible_bytes_before"] == 3
    assert first.get("pin", digest=ref) == "shared"
    assert len(first.inventory()) == 1 and not second.inventory()
    assert other.get("unmanaged") == "keep" and deep.get("deep") == "untouched"
    assert journal.read_bytes() == b"unrelated state"
    assert collect_projects(root, apply=True)["expired_names"] == 0


def test_gc_ignores_foreign_files_and_refuses_linked_stores(tmp_path, monkeypatch, capsys):
    root = tmp_path / "contexts"
    monkeypatch.setenv("AAR_CONTEXT_ROOT", str(root))
    target = ContextStore.for_project(tmp_path)
    outside = tmp_path / "other.sqlite"
    outside.hardlink_to(target.path)
    before = outside.read_bytes()
    with pytest.raises(ValueError, match="regular"):
        ContextStore.for_project(tmp_path)
    foreign = root / ("0" * 64 + ".sqlite3")
    foreign.write_bytes(b"")
    bad = root / ("f" * 64 + ".sqlite3")
    bad.write_bytes(b"not sqlite")
    assert admin(["context", "gc", "--root", str(root), "--apply"]) == 1
    result = json.loads(capsys.readouterr().out)
    assert result["stores"] == 0 and result["skipped"] == 3
    assert outside.read_bytes() == before
    assert not foreign.read_bytes() and bad.read_bytes() == b"not sqlite"
    assert admin(["context", "gc", "--root", "relative", "--apply"]) == 2
    with pytest.raises(sqlite3.OperationalError):
        ContextStore(tmp_path / "absent", create=False)
    assert not (tmp_path / "absent").exists()


def test_giant_values_do_not_allocate_a_json_copy_for_inspection_or_exclusion(monkeypatch):
    import aar.runtime.programming as programming

    encode = programming.canonical_json_bytes
    large = "x" * 2_000_000

    def guarded(value):
        assert isinstance(value, str) and len(value) <= 256
        return encode(value)

    monkeypatch.setattr(programming, "canonical_json_bytes", guarded)
    summary = PlainPythonWorkspaceBackend._variable_summary("large", large)
    assert summary.preview == '"' + "x" * 255
    with pytest.raises(_PortableValueError, match="byte limit"):
        _portable_value({"items": [large] * 20}, max_bytes=1_048_576)


def test_checkpoint_constraints_do_not_change_json_results_or_pollute_later_names():
    class Label(str):
        pass

    class Quantity(int):
        pass

    shared = [1]
    projected = {"z": shared, "a": shared}
    assert _portable_value(projected) == {"a": [1], "z": [1]}
    captured = set()
    for value, reason in [
        (projected, "order"),
        ({"a": shared, "b": shared}, "shared"),
        ({"a": shared, "b": Quantity(1)}, "subclass"),
        ({Label("a"): 1}, "subclass"),
    ]:
        with pytest.raises(_PortableValueError, match=reason):
            _portable_value(value, checkpoint_containers=captured)
        assert not captured
    assert _portable_value(shared, checkpoint_containers=captured) == [1]
    with pytest.raises(_PortableValueError, match="shared"):
        _portable_value([shared], checkpoint_containers=captured)


def test_random_access_deduplication_and_pinned_alias(tmp_path, monkeypatch):
    path = tmp_path / "context.sqlite"
    now = [100]
    monkeypatch.setattr("aar.context.time.time", lambda: now[0])
    data = ("中文🐍abcdef" * 20_000) + "\n"
    size = len(data.encode())
    store = ContextStore(path, max_bytes=size)
    digest = store.put("evidence", data)
    assert store.put("草稿", data, ttl_seconds=5) == digest
    assert store.collect()["logical_bytes"] == size
    assert store.collect()["compressed_bytes"] < size
    other = ContextStore(path)
    assert other.max_bytes == size
    assert other.slice("evidence", 16_382, 32_770, digest=digest) == data[16_382:32_770]
    assert other.slice("evidence", len(data), len(data) + 1) == ""
    marker = data[16_380:16_390]
    assert other.find("evidence", marker, 16_380, digest=digest) == 16_380
    assert other.find("evidence", marker, 16_381) == data.find(marker, 16_381)
    assert other.find("evidence", "🐍", 16_384) == data.find("🐍", 16_384)
    assert other.find("evidence", "absent") == -1
    with pytest.raises(ValueError, match="limit"):
        other.slice("evidence", 0, 65_537)
    with pytest.raises(ContextCapacityError):
        other.put("too much", "!")
    with pytest.raises(ValueError, match="already bound"):
        store.put("evidence", "changed")
    now[0] = 105
    preview = other.collect()
    assert preview["expired_names"] == ["草稿"]
    assert preview["collectible_bytes_before"] == 0
    assert len(store.inventory()) == 2
    assert other.collect(apply=True)["logical_bytes"] == size
    assert store.get("evidence", digest=digest) == data
    with pytest.raises(KeyError):
        store.get("草稿")


def test_quota_and_gc_are_atomic_and_recheck_retention(tmp_path, monkeypatch):
    clock = [200]
    monkeypatch.setattr("aar.context.time.time", lambda: clock[0])
    store = ContextStore(tmp_path / "scratch.sqlite", max_bytes=8)
    digest = store.put("sample", "a" * 8, ttl_seconds=10)
    clock[0] += 10
    assert store.collect()["collectible_bytes_before"] == 8
    with pytest.raises(ContextCapacityError):
        store.put("oversize", "9" * 9)
    assert store.get("sample") == "a" * 8
    store.set_retention("sample", digest, ttl_seconds=None)
    assert store.collect(apply=True)["expired_names"] == []
    store.set_retention("sample", digest, ttl_seconds=1)
    clock[0] += 1
    store.put("sample", {"n": 2})
    assert store.get("sample") == {"n": 2}
    with pytest.raises(ValueError, match="digest"):
        store.get("sample", digest=digest)
    with pytest.raises(ValueError, match="digest"):
        store.set_retention("sample", digest, ttl_seconds=1)
    assert store.collect()["logical_bytes"] == 7
    with pytest.raises(ValueError, match="boolean"):
        store.collect(apply=1)
    with pytest.raises(ValueError, match="positive"):
        store.put("bad", "x", ttl_seconds=-1)


def test_simultaneous_writers_cannot_both_consume_last_slot(tmp_path):
    path = tmp_path / "shared.sqlite"
    store = ContextStore(path, max_bytes=6)

    def put(name):
        try:
            return ContextStore(path).put(name, name * 6)
        except ContextCapacityError:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(put, ["a", "b"]))
    assert results.count(None) == 1
    assert len(store.inventory()) == 1
    assert store.collect()["logical_bytes"] == 6


def test_store_rejects_foreign_database_and_damaged_blocks(tmp_path):
    foreign = tmp_path / "foreign.sqlite"
    with sqlite3.connect(foreign) as db:
        db.execute("CREATE TABLE evidence (v TEXT)")
    before = foreign.read_bytes()
    with pytest.raises(ValueError, match="unrelated"):
        ContextStore(foreign)
    assert foreign.read_bytes() == before
    store = ContextStore(tmp_path / "store.sqlite")
    store.put("raw", "x" * 35_000)
    with sqlite3.connect(store.path) as db:
        db.execute("DELETE FROM blocks WHERE ordinal=1")
    assert store.slice("raw", 0, 10) == "x" * 10
    with pytest.raises(ValueError, match="missing"):
        store.slice("raw", 16_383, 16_385)
    with pytest.raises(ValueError, match="missing"):
        store.get("raw")


def test_ipython_collects_only_selected_references_and_can_recall_by_digest(tmp_path, monkeypatch):
    profile = tmp_path / "ipython"
    monkeypatch.setenv("IPYTHONDIR", str(profile))
    backend = SupervisedIPythonWorkspaceBackend()
    handle = backend.create(WorkspaceRef(value="workspace-gc"), SessionRef(value="session-gc"))

    def execute(code):
        nonlocal handle
        response = backend.execute(
            OperationRef(value=f"exec-gc-{handle.revision}"),
            handle,
            WorkspaceProgramSpec(code=code),
        )
        handle = handle.model_copy(update={"revision": response.revision_after})
        assert response.status == "succeeded", [
            e.data for e in response.events if e.kind == "exception"
        ]
        return response.result

    try:
        execute(
            f"path = {str(tmp_path / 'ctx.sqlite')!r}\n"
            "payload = '資料' * 300_000\n"
            "keep = 17\n"
            "ref = aar_context(path).put('large', payload)\n"
            "payload"
        )
        assert execute("get_ipython().history_manager.enabled") is False
        assert not list(profile.rglob("history.sqlite*"))
        assert execute("aar_vars('payload')")["variables"][0]["length"] == 600_000
        assert execute("aar_gc('payload', outputs=True)")["applied"] is False
        assert execute("len(payload)") == 600_000
        execute(
            """\
try:
    aar_gc("payload", "aar_query", apply=True)
except ValueError:
    assert len(payload) == 600_000
else:
    raise AssertionError("protected helper removed")
"""
        )
        execute("payload")
        execute("removed = aar_gc('payload', outputs=True, apply=True)")
        assert (
            execute(
                "assert 'payload' not in globals() and '_0' not in globals() and not Out\n"
                "assert keep == 17\n"
                "aar_context(path).slice('large', 599_996, 600_000, digest=ref)"
            )
            == "資料資料"
        )
        checkpoint = backend.checkpoint(
            OperationRef(value="ck-gc"), handle, WorkspaceCheckpointPolicy(), "trace-gc"
        )
        assert {v.name for v in checkpoint.values} == {"keep", "path", "ref", "removed"}
        assert not checkpoint.exclusions
    finally:
        backend.shutdown()
