from __future__ import annotations

import hashlib
import json
import tomllib
from pathlib import Path

from aar.compat.assets import (
    CODEX_ROOT,
    HERMES_ROOT,
    OPTIONAL_SKILL_FILES,
    SKILL_FILES,
    verify_profiles,
)
from aar.mcp.server import OPERATION_SKILL_VERSION

ROOT = Path(__file__).resolve().parents[1]


def test_checked_in_host_profiles_match_generator() -> None:
    assert verify_profiles(ROOT) == []


def test_bundles_copy_every_canonical_skill_byte() -> None:
    canonical = ROOT / "skills" / "aar-operations"
    for relative in SKILL_FILES:
        expected = (canonical / relative).read_bytes()
        assert (ROOT / CODEX_ROOT / "skills/aar-operations" / relative).read_bytes() == expected
        assert (ROOT / HERMES_ROOT / "skills/aar-operations" / relative).read_bytes() == expected
    optional = ROOT / "skills" / "aar-ipython-codegraph"
    context_skill = ROOT / "skills/aar-ipython-rlm-long-context"
    for relative in OPTIONAL_SKILL_FILES:
        assert (ROOT / CODEX_ROOT / "skills" / context_skill.name / relative).read_bytes() == (
            context_skill / relative
        ).read_bytes()
        expected = (optional / relative).read_bytes()
        assert (
            ROOT / CODEX_ROOT / "skills/aar-ipython-codegraph" / relative
        ).read_bytes() == expected
        assert (
            ROOT / HERMES_ROOT / "skills/aar-ipython-codegraph" / relative
        ).read_bytes() == expected


def test_operation_skill_distinguishes_deferred_loading_from_native_runtime_proof() -> None:
    content = (ROOT / "skills/aar-operations/SKILL.md").read_text(encoding="utf-8")
    assert "`tool_search`" in content
    assert "`mcp__aar__aar_capabilities`" in content
    assert "Tool search only loads a deferred native tool; it is not runtime evidence." in content


def test_profile_contract_binds_runtime_configs_and_skill() -> None:
    contract = json.loads((ROOT / "profiles/host-profiles-v1.json").read_text(encoding="utf-8"))
    metadata = json.loads(
        (ROOT / "skills/aar-operations/metadata.json").read_text(encoding="utf-8")
    )
    assert contract["package"]["python_requires"] == ">=3.11,<3.15"
    assert contract["operation_skill"]["digest"] == metadata["skill_digest"]
    assert contract["operation_skill"]["version"] == OPERATION_SKILL_VERSION
    for host in ("codex", "hermes"):
        profile = contract["profiles"][host]
        content = (ROOT / profile["bundle"] / profile["config_file"]).read_bytes()
        assert profile["config_digest"] == f"sha256:{hashlib.sha256(content).hexdigest()}"


def test_codex_plugin_uses_single_development_cachebuster() -> None:
    manifest = json.loads(
        (
            ROOT / "profiles/codex/plugins/adaptive-agent-runtime/.codex-plugin/plugin.json"
        ).read_text(encoding="utf-8")
    )
    assert manifest["version"].startswith("0.6.1-a2+codex.")
    assert manifest["version"].count("+codex.") == 1
    skills = ROOT / CODEX_ROOT / manifest["skills"]
    for prompt in manifest["interface"]["defaultPrompt"]:
        name = prompt.split("$", 1)[1].split()[0]
        assert (skills / name / "SKILL.md").is_file()
        assert (skills / name / "agents/openai.yaml").is_file()


def test_codex_plugin_default_prompts_fit_host_limit() -> None:
    manifest = json.loads(
        (
            ROOT / "profiles/codex/plugins/adaptive-agent-runtime/.codex-plugin/plugin.json"
        ).read_text(encoding="utf-8")
    )
    prompts = manifest["interface"]["defaultPrompt"]
    assert 1 <= len(prompts) <= 3
    assert all(isinstance(prompt, str) and len(prompt) <= 128 for prompt in prompts)


def test_codex_profile_uses_package_exported_host_launcher() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    config = json.loads((ROOT / CODEX_ROOT / ".mcp.json").read_text(encoding="utf-8"))
    server = config["mcpServers"]["aar"]
    assert server["command"] == "aar-codex-mcp"
    assert server["args"] == []
    assert project["project"]["scripts"][server["command"]] == "aar.compat.codex_mcp:main"


def test_hermes_distribution_tracks_current_profile_release() -> None:
    distribution = (ROOT / HERMES_ROOT / "distribution.yaml").read_text(encoding="utf-8")
    assert "version: 0.6.1a2.dev20261119\n" in distribution


def test_hermes_runtime_config_and_review_map_are_equivalent() -> None:
    root = ROOT / HERMES_ROOT
    review_map = json.loads((root / "mcp.json").read_text(encoding="utf-8"))["aar"]
    config = (root / "config.yaml").read_text(encoding="utf-8")
    assert f"command: {review_map['command']}" in config
    assert f"connect_timeout: {review_map['connect_timeout']}" in config
    assert f"timeout: {review_map['timeout']}" in config


def test_hermes_profile_requires_explicit_provider_ready_runtime_binding() -> None:
    root = ROOT / HERMES_ROOT
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    review_map = json.loads((root / "mcp.json").read_text(encoding="utf-8"))["aar"]
    expected_args = [
        "--runtime-home",
        "${AAR_RUNTIME_HOME}",
        "--route-catalog",
        "${AAR_ROUTE_CATALOG}",
        "--default-route-profile",
        "${AAR_DEFAULT_ROUTE_PROFILE}",
    ]
    assert review_map["command"] == "aar-hermes-mcp"
    assert review_map["args"] == expected_args
    assert project["project"]["scripts"][review_map["command"]] == "aar.compat.hermes_mcp:main"

    config = (root / "config.yaml").read_text(encoding="utf-8")
    for value in expected_args:
        assert value in config
    distribution = (root / "distribution.yaml").read_text(encoding="utf-8")
    for name in ("AAR_RUNTIME_HOME", "AAR_ROUTE_CATALOG", "AAR_DEFAULT_ROUTE_PROFILE"):
        assert f"  - name: {name}\n" in distribution
        assert f"${{{name}}}" in json.dumps(review_map)
