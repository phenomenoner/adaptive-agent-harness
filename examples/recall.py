"""Save a large input in a child process and answer a follow-up after it exits.

Run from the repository with uv run --locked python examples/recall.py.
The example uses synthetic data and a temporary directory. No model is called.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from aar.context import ContextStore


def save(database: Path) -> None:
    source = "ok\n" * 400_000 + "refund=42"
    digest = ContextStore(database).put("orders", source, ttl_seconds=3600)
    print(digest)


def recall(database: Path, digest: str) -> str:
    store = ContextStore(database, create=False)
    start = store.find("orders", "refund=", digest=digest)
    if start == -1:
        raise LookupError("Refund missing")
    return store.slice("orders", start, start + 80, digest=digest).splitlines()[0]


def main() -> None:
    with TemporaryDirectory() as folder:
        path = Path(folder) / "example.sqlite3"
        # Only the digest crosses stdout. The writer and its variables are gone.
        digest = subprocess.check_output(
            [sys.executable, __file__, "--save", str(path)], text=True
        ).strip()
        (item,) = ContextStore(path, create=False).inventory()
        excerpt = recall(path, digest)
        if item["characters"] != 1_200_009 or excerpt != "refund=42":
            raise RuntimeError("Unexpected evidence")
        print(f"Stored {item['characters']:,} characters. Writer exited.")
        print(f"Recovered {len(excerpt)} characters: {excerpt}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--save":
        save(Path(sys.argv[2]))
    elif len(sys.argv) == 1:
        main()
    else:
        raise SystemExit("Usage: python examples/recall.py")
