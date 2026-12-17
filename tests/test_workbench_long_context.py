"""Real IPython, SQLite, broker, dispatch and recovery with scripted model receipts."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest
from test_rlm_workbench import (
    FIXED_NOW_MS,
    commit_pending_ticket_success,
    workbench_envelope,
    workbench_request,
)
from test_workbench_cell_feedback import CallerCase

from aar.canonical import canonical_json_bytes, canonical_sha256
from aar.context import ContextStore
from aar.runtime.programming import WorkspaceOperationConflict
from aar.runtime.reference_host import ReferenceHost
from aar.runtime.rlm_workbench import RlmWorkbenchConflict, RlmWorkbenchModelCallBudgetExceeded
from aar.runtime.workspace_models import WorkspaceEnvironmentFingerprint, WorkspaceProgramSpec
from aar.schemas import OperationRef


def cell(code):
    return {"kind": "execute_cell", "code": code, "expected_result_hint": None}


def finish(case, answer):
    return case.send(
        {
            "kind": "finalize",
            "output": {"answer": answer, "artifacts": []},
            "artifact_stage_ids": [],
        }
    )


def settle(case, response):
    ticket = case.pending()
    commit_pending_ticket_success(
        case.host.caller_work,
        case.database,
        case.request,
        ticket,
        prefix=f"scripted-{ticket.suspension_revision}",
        output_text=canonical_json_bytes(response).decode(),
    )


def prompt(case):
    return json.loads(case.pending().root["request"]["prompt"])


def test_split_external_evidence_across_cells_and_merge_in_ipython(tmp_path: Path):
    store = ContextStore(tmp_path / "evidence.sqlite")
    # A deterministic task over data far larger than the root and leaf prompts.
    block = "unrelated record\n" * 60_000
    digest = store.put("source", "red=12" + block + "blue=30")
    case = CallerCase(tmp_path, max_calls=5)
    try:
        case.run()
        for index, (piece, value) in enumerate([("red=12", "12"), ("blue=30", "30")]):
            label = piece.split("=")[0] + "="
            setup = (
                f"path = {str(store.path)!r}\nref = {digest!r}\nanswers = []\n" if not index else ""
            )
            code = (
                setup + f"start = aar_context(path).find('source', {label!r}, digest=ref)\n"
                "assert start >= 0\n"
                f"end = start + {len(piece)}\n"
                "piece = aar_context(path).slice('source', start, end, digest=ref)\n"
                "answers.append(int(aar_query('Extract the count: ' + piece)))\n"
                "sum(answers)"
            )
            assert case.send(cell(code)).phase == "waiting_external"
            ticket = case.pending().root
            assert ticket["owner"]["kind"] == "cell"
            assert ticket["request"]["prompt"] == "Extract the count: " + piece
            assert (
                ticket["request"]["route_binding"]
                == case.request.root["spec"]["model"]["route_binding"]
            )
            assert ticket["request"]["response_contract"]["schema"]["required"] == ["answer"]
            settle(case, {"answer": value})
            assert case.run().phase == "waiting_external"
            root = prompt(case)
            assert root["execution_budget"]["remaining_model_calls"] == 3 - 2 * index
            assert root["last_committed_cell"]["result"]["result"] == (12 if not index else 42)
            assert "unrelated record" not in json.dumps(root)
            assert not case.host.rlm_workbench._broker_sessions
            assert not case.host.program_workspace._rebind_receipts
            assert all(v is None for v in case.host.program_workspace._receipts.values())
        result = finish(case, "42")
        assert result.model_calls == 5 and result.python_cells == 2
        assert (result.input_tokens, result.output_tokens) == (35, 15)
        assert len(result.root["usage_receipt_digests"]) == 5
        with sqlite3.connect(case.database) as db:
            assert db.execute(
                "SELECT sequence, state FROM broker_calls ORDER BY sequence"
            ).fetchall() == [(1, "succeeded"), (3, "succeeded")]
            rows = db.execute(
                "SELECT pre_checkpoint_digest, post_checkpoint_digest "
                "FROM rlm_workbench_cells ORDER BY cell_index"
            ).fetchall()
            assert rows[0][1] == rows[1][0]
            assert rows[1][1] == result.final_checkpoint_digest
            assert (
                db.execute("SELECT COUNT(*) FROM workspace_checkpoint_catalog").fetchone()[0] == 3
            )
    finally:
        case.host.close()


def test_subquery_counts_against_next_planner_turn(tmp_path):
    case = CallerCase(tmp_path, max_calls=2)
    try:
        case.run()
        case.send(cell("reply = aar_query('one leaf')"))
        settle(case, {"answer": "ok"})
        with pytest.raises(RlmWorkbenchModelCallBudgetExceeded):
            case.run()
        with sqlite3.connect(case.database) as db:
            assert db.execute("SELECT COUNT(*) FROM caller_work_tickets").fetchone()[0] == 2
    finally:
        case.host.close()


def test_budget_denies_leaf_before_broker_intent(tmp_path):
    case = CallerCase(tmp_path, max_calls=1)
    try:
        case.run()
        with pytest.raises(RlmWorkbenchConflict, match="no model subquery budget"):
            case.send(cell("aar_query('denied')"))
        with sqlite3.connect(case.database) as db:
            assert db.execute("SELECT COUNT(*) FROM broker_calls").fetchone()[0] == 0
            assert db.execute("SELECT COUNT(*) FROM caller_work_tickets").fetchone()[0] == 1
    finally:
        case.host.close()


def test_compact_feedback_then_restore_after_prepared_planner_loss(tmp_path):
    case = CallerCase(tmp_path, max_calls=4)
    try:
        case.run()
        directive = cell("runs = globals().get('runs', 0) + 1\npayload = 'x'*63000\npayload")
        assert case.send(directive).phase == "waiting_external"
        last = prompt(case)["last_committed_cell"]
        assert last["source"] == directive
        old = OperationRef.model_validate(last["result"]["operation"])
        handle = case.host.rlm_workbench.workspace_handle(case.record.operation)
        with pytest.raises(WorkspaceOperationConflict, match="already committed"):
            case.host.program_workspace.execute(old, handle, WorkspaceProgramSpec(code="runs += 1"))
        assert "result" not in last["result"]
        assert last["feedback_projection"]["omitted_value"]["digest"] == canonical_sha256(
            "x" * 63000
        )
        assert len(case.pending().root["request"]["prompt"]) <= 65_536
        with sqlite3.connect(case.database) as db:
            result_json, digest = db.execute(
                "SELECT result_json, result_digest FROM rlm_workbench_cells"
            ).fetchone()
            assert json.loads(result_json)["result"] == "x" * 63000
            assert canonical_sha256(json.loads(result_json)) == digest == last["result_digest"]
        prepare_successor(case, "assert runs == 1\nlen(payload)")
        restart(case)
        assert case.host.rlm_workbench.recover_indeterminate(case.host.runtime_generation) == 1
        assert case.run().phase == "waiting_external"
        assert prompt(case)["last_committed_cell"]["result"]["result"] == 63000
        result = finish(case, "63000")
        assert result.python_cells == 2 and result.model_calls == 3
        manifest = case.host.registry.workspace_checkpoint_manifest(result.final_checkpoint_digest)
        assert manifest is not None
        assert {v.name: v.value for v in manifest.values} == {"payload": "x" * 63000, "runs": 1}
    finally:
        case.host.close()


def test_failed_cell_keeps_exception_and_consumes_staging_capacity(tmp_path):
    case = CallerCase(tmp_path)
    try:
        case.run()
        assert (
            case.send(
                cell(
                    "aar_artifact('draft.txt', b'draft', 'text/plain')\n"
                    "for i in range(20): aar_display('x' * 6000)\n"
                    "raise ValueError('needs correction')"
                )
            ).phase
            == "waiting_external"
        )
        root = prompt(case)
        last = root["last_committed_cell"]
        assert last["result"]["status"] == "failed"
        assert last["feedback_projection"]["omitted_events"] >= 20
        assert any(
            e["kind"] == "exception" and e["data"]["message"] == "needs correction"
            for e in last["result"]["events"]
        )
        assert not root["committed_artifacts"]
        assert root["artifact_capacity"] == {
            "remaining_count": root["execution_budget"]["max_artifact_count"] - 1,
            "remaining_bytes": root["execution_budget"]["max_artifact_bytes"] - 5,
        }
        assert case.send({"kind": "invalid"}).phase == "waiting_external"
        corrected = prompt(case)
        assert corrected["last_committed_cell"] == last
        assert corrected["execution_budget"]["remaining_model_calls"] == 2
    finally:
        case.host.close()


def restart(case):
    case.host.close()
    case.host = ReferenceHost(
        case.database,
        now_ms=lambda: FIXED_NOW_MS,
        enable_durable_dispatch=False,
        dispatcher_concurrency=1,
    )


def test_waiting_restart_preserves_variables_and_original_artifact_generation(tmp_path):
    case = CallerCase(tmp_path)
    try:
        case.run()
        restart(case)  # No cell yet. Only this boundary can create an empty workspace.
        case.send(cell("value = 21\naar_artifact('value.txt', '21', 'text/plain')"))
        stages = prompt(case)["last_committed_cell"]["artifact_stage_ids"]
        assert len(stages) == 1
        restart(case)
        case.send(cell("value *= 2\nvalue"))
        assert prompt(case)["last_committed_cell"]["result"]["result"] == 42
        restart(case)
        result = case.send(
            {
                "kind": "finalize",
                "output": {"answer": "42", "artifacts": []},
                "artifact_stage_ids": stages,
            }
        )
        assert result.python_cells == 2 and result.model_calls == 3
        assert result.root["artifact_bindings"][0]["workspace_generation"] == 1
        final = case.host.registry.workspace_checkpoint_manifest(result.final_checkpoint_digest)
        assert final.source_handle.generation == 3
        assert {v.name: v.value for v in final.values} == {"value": 42}
    finally:
        case.host.close()


@pytest.mark.parametrize("problem", ["missing", "excluded"])
def test_waiting_restart_never_runs_a_cell_on_partial_state(tmp_path, problem):
    case = CallerCase(tmp_path)
    try:
        case.run()
        case.send(cell("value = object()" if problem == "excluded" else "value = 21"))
        if problem == "missing":
            with sqlite3.connect(case.database) as db:
                db.execute(
                    "DELETE FROM workspace_checkpoint_catalog WHERE manifest_digest IN "
                    "(SELECT checkpoint_digest FROM rlm_workbench_jobs)"
                )
        restart(case)
        with pytest.raises(RlmWorkbenchConflict, match="incomplete or stale"):
            case.send(cell("value = 0"))
        with sqlite3.connect(case.database) as db:
            assert db.execute("SELECT COUNT(*) FROM rlm_workbench_cells").fetchone()[0] == 1
    finally:
        case.host.close()


def test_live_alias_can_be_removed_before_a_later_clean_restart(tmp_path):
    case = CallerCase(tmp_path)
    try:
        case.run()
        case.send(cell("a = b = []"))
        case.send(cell("a.append(21)\nassert b == [21]\ndel b"))
        restart(case)
        case.send(cell("a[0] * 2"))
        assert prompt(case)["last_committed_cell"]["result"]["result"] == 42
    finally:
        case.host.close()


def test_quarantined_checkpoint_does_not_block_a_new_job(tmp_path):
    case = CallerCase(tmp_path)
    try:
        case.run()
        case.send(cell("a = b = []"))
        prepare_successor(case, "a.append(42)")
        blocked = case.record.operation
        restart(case)
        case.request = workbench_request(
            case.host, execution_mode="caller_delegated", require_named_artifacts=False
        )
        case.request.root["context"].update(
            request_id="another-request", idempotency_key="another-idempotency-key"
        )
        case.record = case.host.submit_rlm_workbench(
            workbench_envelope(case.host, case.request), case.request
        )
        assert case.record.operation != blocked
        case.host.recover_durable()
        assert case.run().phase == "waiting_external"
        assert case.send(cell("6 * 7")).phase == "waiting_external"
        assert prompt(case)["last_committed_cell"]["result"]["result"] == 42
        assert case.host.registry.get(blocked).state.value == "indeterminate"
        assert case.host.registry.recovery_decisions(blocked)[0].decision == "quarantine"
    finally:
        case.host.close()


def prepare_successor(case, code):
    settle(case, cell(code))
    assert case.host.registry.claim_next(
        runtime_generation=case.host.runtime_generation,
        dispatcher_generation=case.host.runtime_generation,
        owner_digest=canonical_sha256("restart-owner"),
        lease_duration_ms=30_000,
    ) is not None


@pytest.mark.parametrize("claimed", [False, True], ids=["waiting", "claimed"])
@pytest.mark.parametrize(
    ("setup", "probe", "reason"),
    [
        ("a = b = []", "a.append(1)\nlen(b)", "shared"),
        ("a = [{}] * 2", "a[0]['k'] = 1\nlen(a[1])", "shared"),
        ("a = {'nested': {'z': 1, 'a': 2}}", "list(a['nested'])", "order"),
        ("a = [__import__('collections').defaultdict(int, n=1)]", "a[0]['k']", "subclass"),
        ("a = 42", "a + 1", "legacy"),
    ],
    ids=["aliases", "nested-alias", "dict-order", "subclass", "legacy"],
)
def test_restart_refuses_lossy_or_legacy_checkpoint(tmp_path, claimed, setup, probe, reason):
    case = CallerCase(tmp_path)
    try:
        if reason == "legacy":
            # Reproduce the old fingerprint with an otherwise valid, self-consistent manifest.
            backend = case.host.program_workspace
            backend._environment = WorkspaceEnvironmentFingerprint.current(
                extra=(("ipython_version", backend.descriptor.version),)
            )
        case.run()
        assert case.send(cell(setup)).phase == "waiting_external"
        last = prompt(case)["last_committed_cell"]
        live = case.host.registry.workspace_checkpoint_manifest(last["post_checkpoint_digest"])
        assert live is not None
        if claimed:
            prepare_successor(case, probe)
        restart(case)
        if claimed:
            op = case.record.operation
            assert case.host.rlm_workbench.recover_indeterminate(case.host.runtime_generation) == 0
            assert case.host.registry.get(op).state.value == "indeterminate"
            (decision,) = case.host.registry.recovery_decisions(op)
            assert decision.decision == "quarantine"
            assert decision.reason_code == "workbench_checkpoint_incomplete"
            assert decision.successor_attempt is None
            # A lost job must not obstruct the next dispatch scan or retry forever.
            case.host.recover_durable()
            assert case.host.registry.recovery_decisions(op) == (decision,)
            assert all(r.operation != op for r in case.host.registry.list_recovery_candidates())
        else:
            with pytest.raises(RlmWorkbenchConflict, match="incomplete or stale"):
                case.send(cell(probe))
        if reason == "legacy":
            assert live.environment != case.host.program_workspace.environment
            assert not live.exclusions
        else:
            assert any(reason in entry.reason for entry in live.exclusions)
        with sqlite3.connect(case.database) as db:
            assert db.execute("SELECT COUNT(*) FROM rlm_workbench_cells").fetchone()[0] == 1
    finally:
        case.host.close()


@pytest.mark.parametrize("claimed", [False, True], ids=["waiting", "claimed"])
def test_restart_keeps_independent_trees_and_unresolved_checks(tmp_path, claimed):
    case = CallerCase(tmp_path, max_calls=6)
    check = "assert a['nested'], 'first check failed'"
    try:
        case.run()
        case.send(cell("a = {'nested': []}\nb = {'nested': []}"))
        failed = case.send(cell(check))
        assert failed.phase == "waiting_external"
        first = prompt(case)["last_committed_cell"]
        assert first["result"]["status"] == "failed"
        inspect = "a['nested'].append(1)\n[len(a['nested']), len(b['nested'])]"
        if claimed:
            prepare_successor(case, inspect)
        restart(case)
        if claimed:
            assert case.host.rlm_workbench.recover_indeterminate(case.host.runtime_generation) == 1
            assert case.run().phase == "waiting_external"
        else:
            assert case.send(cell(inspect)).phase == "waiting_external"
        result = prompt(case)
        assert result["last_committed_cell"]["result"]["result"] == [1, 0]
        assert result["unresolved_cell_failure"]["source_digest"] == first["source_digest"]
        assert result["unresolved_cell_failure"]["result_digest"] == first["result_digest"]
        assert case.send(cell(check)).phase == "waiting_external"
        assert prompt(case)["last_committed_cell"]["result"]["status"] == "succeeded"
        assert "unresolved_cell_failure" not in prompt(case)
    finally:
        case.host.close()
