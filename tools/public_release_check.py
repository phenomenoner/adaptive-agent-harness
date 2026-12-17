#!/usr/bin/env python3
"""Fail closed on public-release hygiene and documentation portability."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import tomllib
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TRANSLATIONS = {
    "README.ar.md",
    "README.cs.md",
    "README.de.md",
    "README.es.md",
    "README.fi.md",
    "README.fr.md",
    "README.it.md",
    "README.ja.md",
    "README.ko.md",
    "README.lt.md",
    "README.no.md",
    "README.pt-BR.md",
    "README.ru.md",
    "README.th.md",
    "README.vi.md",
    "README.zh-CN.md",
    "README.zh-TW.md",
}

ALLOWED_BINARY_SHA256 = {
    "docs/assets/long-context.jpg": (
        "f46c4d1aff9ade925c3dfaa08af31245d45c58ea4c5ee009f3379ceab8d0b421"
    ),
    "profiles/codex-public/adaptive-agent-workspace/assets/icon.png": (
        "9aa1490c04409c53fccef5f977268c166ffbf1b1795492e8462ac6453bcc6390"
    ),
    "profiles/codex-public/adaptive-agent-workspace/assets/logo-dark.png": (
        "fb905a1cf55f83f8e07e086626c15958fde7eb100519ca0eeec1adeda158eb8f"
    ),
    "profiles/codex-public/adaptive-agent-workspace/assets/logo.png": (
        "fb905a1cf55f83f8e07e086626c15958fde7eb100519ca0eeec1adeda158eb8f"
    ),
    "website/assets/fonts/manrope-cyrillic.woff2": (
        "447c49583b1b735cc6f566151db1d24354cec41076c55dd98455cfbde9e806c1"
    ),
    "website/assets/fonts/manrope-latin-ext.woff2": (
        "2f7335119075b2079f1d882530bbc18728461612bf90743203d73a74a48f4d9b"
    ),
    "website/assets/fonts/manrope-latin.woff2": (
        "8c2def024c1bf31aacf3624ae3c4d701269b4ec3dc765c04830839f0d36b2d9e"
    ),
    "website/assets/fonts/manrope-vietnamese.woff2": (
        "dbf64d973b3987844df30992c93f47d24ac8935ee8c9b1e320942aeb1b367703"
    ),
    "website/assets/fonts/newsreader-latin-ext.woff2": (
        "d8c263970d52e0b94b3d5d4250d5962fe39f8f3b6fa9ad13b406d73ff3f4b036"
    ),
    "website/assets/fonts/newsreader-latin.woff2": (
        "48bc8861b9b2ca9300747cad4fd6a3b4ac3028d364df00bd1b72097baa75e509"
    ),
    "website/assets/fonts/newsreader-vietnamese.woff2": (
        "7e7b2f90f01bfa307d6536712eba7dbc9df2c89e837247281d6ff5d9c4781b74"
    ),
}

BYTE_PATTERNS = {
    "private-key": re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "github-token": re.compile(rb"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    "openai-style-key": re.compile(rb"\bsk-[A-Za-z0-9_-]{20,}\b"),
    "slack-token": re.compile(rb"\bxox[baprs]-[A-Za-z0-9-]{12,}\b"),
    "aws-access-key": re.compile(rb"\bAKIA[0-9A-Z]{16}\b"),
    "authorization-header": re.compile(
        rb"authorization\s*:\s*(?:bearer|token)\s+\S+", re.IGNORECASE
    ),
    "machine-local-path": re.compile(
        rb"(?:/" + rb"home/(?!user(?:/|$)|example(?:/|$)|<)[^/\s]+(?:/|$)"
        rb"|/" + rb"mnt/[a-z]/(?!(?:path|project|repo|workspace|example)(?:/|$)|<)"
        rb"[^/\s]+(?:/|$)"
        rb"|[A-Z]:\\Users\\(?!user(?:\\|$)|example(?:\\|$)|<)[^\\/\s]+(?:\\|$)"
        rb"|[A-Z]:\\(?!(?:path|tools|tmp|project|repo|workspace|example|Users|Windows)"
        rb"(?:\\|$)|<)[^\\/\r\n]+(?:\\|$))",
        re.IGNORECASE,
    ),
    "private-message-id": re.compile(
        rb"(?:discord|telegram|message|channel|chat|guild|user)[_-]?(?:id)?"
        rb"\s*[:=]\s*[\"']?\d{15,20}\b",
        re.IGNORECASE,
    ),
    "opaque-task-id": re.compile(
        rb"(?:desktop\s+task|task\s+id)\s+`?[0-9a-f]{8}"
        rb"(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}`?",
        re.IGNORECASE,
    ),
    "local-receipt-path": re.compile(
        rb"(?:^|[\s`])(?:~?/)?\.aar/[A-Za-z0-9._/-]*"
        rb"(?:receipt|summary|trace)[A-Za-z0-9._/-]*",
        re.IGNORECASE,
    ),
    "internal-project-provenance": re.compile(
        rb"(?:AAR-vs-"
        rb"prime-agent-minions/benchmark-"
        rb"plan-[0-9-]+|https://local\.invalid/)",
        re.IGNORECASE,
    ),
}

PROHIBITED_PATH = re.compile(
    r"(^|/)(?:AGENTS\.md$|WAL\.md$|\.env(?:$|\.)|\.data(?:/|$)|\.private(?:/|$)|secrets?(?:/|$)|"
    r"credentials?(?:/|$)|rollback(?:/|$)|runtime-workspace(?:/|$)|"
    r"[^/]*\.(?:sqlite3?|pem|key)$)",
    re.IGNORECASE,
)
MARKDOWN_LINK = re.compile(r"\]\(([^)]+)\)")


def tracked_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    return [ROOT / item.decode() for item in result.stdout.split(b"\0") if item]


def github_slug(heading: str) -> str:
    heading = re.sub(r"<[^>]+>", "", heading)
    heading = re.sub(r"!\[([^]]*)\]\([^)]+\)", r"\1", heading)
    heading = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", heading)
    for marker in ("`", "*", "_", "~"):
        heading = heading.replace(marker, "")
    heading = heading.strip().lower()
    output: list[str] = []
    for character in heading:
        category = unicodedata.category(character)
        if character.isspace():
            output.append("-")
        elif character == "-" or category[0] in {"L", "N", "M"}:
            output.append(character)
    return "".join(output)


def release_identity_failures(root: Path, translation_names: set[str]) -> list[dict[str, str]]:
    """Bind the current public docs to the package version without rewriting history."""
    failures: list[dict[str, str]] = []
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    version = str(project["project"]["version"])
    tag = f"v{version}"
    required_markers = {
        root / "README.md": (
            f"**Release-contract target:** `{version}` / `{tag}`",
            f"@{tag}",
            "does not establish that",
        ),
        root / "CHANGELOG.md": (
            f"## {version} —",
            "release-contract target",
            "does not establish",
        ),
        root / "docs" / f"RELEASE-{tag}.md": (
            f"# Adaptive Agent Harness {tag}",
            f"Target source reference: `phenomenoner/adaptive-agent-harness@{tag}`",
            "target tag, GitHub prerelease",
            "source file does not claim that publication occurred",
        ),
    }
    for name in sorted(translation_names):
        required_markers[root / "docs" / "i18n" / name] = (
            f"**`{version}` release-contract target**",
            f"@{tag}",
            "source text does not establish publication",
        )
    for path, markers in required_markers.items():
        relative = path.relative_to(root).as_posix()
        if not path.is_file():
            failures.append({"kind": "release-identity-file", "detail": relative})
            continue
        text = path.read_text(encoding="utf-8")
        for marker in markers:
            if marker not in text:
                failures.append(
                    {
                        "kind": "release-identity-marker",
                        "detail": f"{relative} -> {marker}",
                    }
                )
    return failures


def binary_file_failure(relative: str, data: bytes) -> dict[str, str] | None:
    expected = ALLOWED_BINARY_SHA256.get(relative)
    if expected is None and b"\0" in data[:8192]:
        return {"kind": "binary-file", "detail": relative}
    if expected is None:
        return None
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        return {
            "kind": "binary-file-digest",
            "detail": f"{relative} -> sha256:{actual}",
        }
    return None


def main() -> int:
    files = tracked_files()
    failures: list[dict[str, str]] = []

    if len(files) < 150:
        failures.append({"kind": "tracked-file-floor", "detail": str(len(files))})

    for required in ("LICENSE", "README.md", "SECURITY.md", "CONTRIBUTING.md"):
        if not (ROOT / required).is_file():
            failures.append({"kind": "missing-required-file", "detail": required})

    translation_dir = ROOT / "docs" / "i18n"
    actual_translations = {path.name for path in translation_dir.glob("README.*.md")}
    if actual_translations != EXPECTED_TRANSLATIONS:
        failures.append(
            {
                "kind": "translation-set",
                "detail": json.dumps(
                    {
                        "missing": sorted(EXPECTED_TRANSLATIONS - actual_translations),
                        "extra": sorted(actual_translations - EXPECTED_TRANSLATIONS),
                    }
                ),
            }
        )
    failures.extend(release_identity_failures(ROOT, actual_translations))

    for path in files:
        relative = path.relative_to(ROOT).as_posix()
        if PROHIBITED_PATH.search(relative):
            failures.append({"kind": "prohibited-path", "detail": relative})
            continue
        data = path.read_bytes()
        binary_failure = binary_file_failure(relative, data)
        if binary_failure is not None:
            failures.append(binary_failure)
            continue
        if relative in ALLOWED_BINARY_SHA256:
            continue
        for name, pattern in BYTE_PATTERNS.items():
            if pattern.search(data):
                failures.append({"kind": name, "detail": relative})
        if path.suffix.lower() != ".md":
            continue
        text = data.decode("utf-8")
        slugs: set[str] = set()
        slug_counts: dict[str, int] = {}
        for line in text.splitlines():
            heading = re.match(r"^#{1,6}\s+(.+?)\s*#*$", line)
            if not heading:
                continue
            base = github_slug(heading.group(1))
            occurrence = slug_counts.get(base, 0)
            slug_counts[base] = occurrence + 1
            slugs.add(base if occurrence == 0 else f"{base}-{occurrence}")
        for target in MARKDOWN_LINK.findall(text):
            target = target.strip()
            if target.startswith("#"):
                if target[1:] not in slugs:
                    failures.append(
                        {
                            "kind": "broken-heading-anchor",
                            "detail": f"{relative} -> {target}",
                        }
                    )
                continue
            target = target.split("#", 1)[0]
            if not target or target.startswith(("http://", "https://", "mailto:")):
                continue
            if not (path.parent / target).resolve().exists():
                failures.append(
                    {"kind": "broken-relative-link", "detail": f"{relative} -> {target}"}
                )

    report = {
        "tracked_files": len(files),
        "translations": len(actual_translations),
        "failures": failures,
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
