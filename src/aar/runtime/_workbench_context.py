"""Small, deterministic views of durable state for the workbench planner."""

from __future__ import annotations

from typing import Any

from aar.canonical import canonical_json_bytes, canonical_sha256


def model_spend(connection: Any, operation_id: str, *, service_managed: bool = False) -> int:
    """Reserve a slot at ticket creation, including outstanding and corrected calls."""
    tickets = connection.execute(
        "SELECT COUNT(*) FROM caller_work_tickets WHERE operation_id=? AND method='model.request'",
        (operation_id,),
    ).fetchone()[0]
    if service_managed:
        # These planner turns have no caller ticket. A started cell consumed a turn.
        tickets += connection.execute(
            "SELECT COUNT(*) FROM rlm_workbench_cells WHERE operation_id=?",
            (operation_id,),
        ).fetchone()[0]
    return int(tickets)


def query_request(prompt: str, spec: dict[str, Any]) -> dict[str, Any]:
    """Bind a single, non-executable leaf answer to the job's admitted route."""
    limit = min(8192, spec["budgets"]["max_result_bytes"])
    schema = {
        "type": "object",
        "properties": {"answer": {"type": "string", "maxLength": limit}},
        "additionalProperties": False,
        "required": ["answer"],
    }
    return {
        "method": "model.request",
        "contract_id": "aar.broker-contract.model-request.v2",
        "prompt": prompt,
        "max_output_bytes": limit,
        "response_contract": {
            "dialect": "https://json-schema.org/draft/2020-12/schema",
            "max_instance_bytes": limit,
            "profile": "aar.json-schema-profile.v1",
            "schema": schema,
            "schema_digest": canonical_sha256(schema),
            "schema_version": "aar.json-contract.v1",
        },
        "route_binding": spec["model"]["route_binding"],
    }


def compact_feedback(cell: dict[str, Any]) -> dict[str, Any]:
    """Keep provenance, status and exception events. Never rewrite the durable receipt."""
    result = dict(cell["result"])
    events = result["events"]
    kept = [event for event in events if event["kind"] == "exception"]
    # Prefer recent observations. Keep original event sequence numbers so a caller
    # can locate the exact evidence, including gaps, in the committed receipt.
    room = 4096
    for event in reversed(events):
        if event["kind"] == "exception":
            continue
        size = len(canonical_json_bytes(event))
        if size <= room:
            kept.append(event)
            room -= size
    result["events"] = sorted(kept, key=lambda event: event["sequence"])
    view = {
        "omitted_events": len(events) - len(kept),
        "original_events": len(events),
        "guidance": "Partial view. Inspect a smaller slice in IPython. Do not replay effects.",
    }
    value = result.get("result")
    if value is not None:
        encoded = canonical_json_bytes(value)
        if len(encoded) > 8192:
            # Omission is distinct from the kernel returning a literal null.
            del result["result"]
            view["omitted_value"] = {
                "json_bytes": len(encoded),
                "digest": canonical_sha256(value),
                "type": type(value).__name__,
            }
    return {**cell, "result": result, "feedback_projection": view}
