"""A local Codex profile pins the verified launcher and uses its own runtime home."""

import json
from pathlib import Path

import pytest

from aar.compat import codex_setup as setup

PLUGIN = Path("plugins/adaptive-agent-runtime")


def test_instance_profile_is_reusable_without_overwriting_the_bundle_or_state(tmp_path):
    bundle = setup.bundled_marketplace()
    launcher = setup.resolve_codex_mcp()
    original = (bundle / PLUGIN / ".mcp.json").read_bytes()
    instance = tmp_path / "工作區 one"
    profile = setup._instance_marketplace(bundle, instance, launcher)
    assert not (instance / "runtime").exists()
    assert setup._plugin_mcp_spec(profile) == (str(launcher), [])
    server = json.loads((profile / PLUGIN / ".mcp.json").read_bytes())["mcpServers"]["aar"]
    assert server["env"] == {setup.RUNTIME_HOME_ENV: str(instance / "runtime")}
    assert (bundle / PLUGIN / ".mcp.json").read_bytes() == original
    assert setup._plugin_mcp_spec(bundle) == ("aar-codex-mcp", [])
    assert setup._instance_marketplace(bundle, instance, launcher) == profile
    other = setup._instance_marketplace(bundle, tmp_path / "two", launcher)
    assert setup._plugin_version(other) != setup._plugin_version(profile)
    skill = PLUGIN / "skills/aar-ipython-rlm-long-context/SKILL.md"
    assert (profile / skill).read_bytes() == (bundle / skill).read_bytes()
    (profile / skill).write_bytes(b"changed")
    with pytest.raises(RuntimeError, match="differs"):
        setup._instance_marketplace(bundle, instance, launcher)
    assert (profile / skill).read_bytes() == b"changed"


def test_instance_lifecycle_resolves_one_runtime_and_preserves_manual_authority(
    tmp_path, monkeypatch, capsys
):
    instance = tmp_path / "new"
    home = instance / "runtime"
    monkeypatch.setenv(setup.RUNTIME_HOME_ENV, str(tmp_path / "unrelated"))
    monkeypatch.setattr(setup, "resolve_codex", lambda *_: Path("codex"))
    calls = []

    def cli(_command, args):
        calls.append(args)
        if args == ("plugin", "marketplace", "list", "--json"):
            return '{"marketplaces":[]}'
        if args == ("plugin", "list", "--marketplace", "aar-local", "--json"):
            return '{"installed":[]}'
        pytest.fail("setup must leave plugin changes to the Codex configuration owner")

    monkeypatch.setattr(setup, "_invoke_codex", cli)
    args = ["--instance-dir", str(instance)]
    assert setup.main([*args, "--skip-preflight", "--codex-config", str(tmp_path / "none")]) == 1
    plan = json.loads(capsys.readouterr().out)
    assert plan["status"] == "manual_authority_required"
    assert plan["codex"]["plugin_mcp_command"] == str(setup.resolve_codex_mcp())
    assert Path(plan["codex"]["marketplace_path"]).parent == instance
    assert not home.exists() and len(calls) == 2
    stopped = []
    monkeypatch.setattr(setup, "stop_codex_supervisor", lambda path: stopped.append(path) or True)
    assert setup.main([*args, "--stop-runtime"]) == 0
    assert stopped == [home]
