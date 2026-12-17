"""Private JSONL worker hosting one supervised IPython namespace."""

from __future__ import annotations

import base64
import contextlib
import functools
import gc
import io
import json
import re
import sys
from typing import Any

import IPython
from IPython.core.interactiveshell import InteractiveShell
from traitlets.config import Config

from aar.canonical import canonical_json_bytes, canonical_sha256
from aar.context import ContextStore
from aar.rlm_workbench_models import WorkspaceBrokerFrame
from aar.runtime.programming import (
    PlainPythonWorkspaceBackend,
    _portable_value,
    _PortableValueError,
)

_HELPERS = frozenset({
    "aar_artifact", "aar_broker", "aar_complete", "aar_display", "aar_progress",
    "aar_vars", "aar_gc", "aar_query", "aar_context",
})


class _HostCallbackError(RuntimeError):
    """An uncaught helper/control failure is not an ordinary user-code error."""


def _host_callback(function):
    @functools.wraps(function)
    def invoke(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except Exception as error:
            raise _HostCallbackError(str(error)) from error

    return invoke


def _write(payload: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n")
    sys.stdout.flush()


class _BoundedStream(io.TextIOBase):
    def __init__(self, remaining: list[int]) -> None:
        self._remaining = remaining
        self._parts: list[str] = []
        self._length = 0
        self.truncated = False

    def write(self, value: str) -> int:
        allowed = min(len(value), self._remaining[0], 8_192 - self._length)
        if allowed:
            self._length += allowed
            self._parts.append(value[:allowed])
            self._remaining[0] -= allowed
        if allowed < len(value):
            self.truncated = True
        return len(value)

    @property
    def text(self) -> str:
        return "".join(self._parts)


def _bounded_display_data(value: Any) -> Any:
    try:
        portable = _portable_value(value, max_bytes=8192)
        if len(canonical_json_bytes(portable)) <= 8_192:
            return portable
    except _PortableValueError:
        pass
    return {"text/plain": f"<{type(value).__name__} display payload excluded>"}


class _Worker:
    def __init__(self) -> None:
        # Even store_history=False creates a session in the user's history.sqlite by
        # default. Our private workers own their namespace and checkpoint state.
        config = Config({"HistoryManager": {"enabled": False}})
        self.shell = InteractiveShell.instance(config=config)
        self._baseline_names = frozenset(self.shell.user_ns)

    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        command = request.get("command")
        if command == "execute":
            return self.execute(request)
        if command == "inspect":
            return {"ok": True, "variables": self.inspect()}
        if command == "checkpoint":
            return {"ok": True, **self.checkpoint(request["policy"])}
        if command == "restore":
            self.restore(request["values"])
            return {"ok": True}
        if command == "close":
            return {"ok": True, "closing": True}
        raise ValueError(f"unsupported worker command: {command}")

    def _is_user_name(self, name: str) -> bool:
        return (
            isinstance(name, str)
            and name not in self._baseline_names
            and name not in _HELPERS
            and PlainPythonWorkspaceBackend._is_user_name(name)
            and re.fullmatch(r"_(?:\d+|i\d*)", name) is None
            and name not in {"__", "___"}
        )

    def variables(self, prefix: str = "", *, offset: int = 0) -> dict[str, Any]:
        """Page through names and shallow sizes without evaluating or printing values."""
        if not isinstance(prefix, str) or type(offset) is not int or offset < 0:
            raise ValueError("expected a text prefix and a nonnegative offset")
        ns = self.shell.user_ns
        names = sorted(n for n in ns if self._is_user_name(n) and n.startswith(prefix))
        page = []
        for name in names[offset : offset + 32]:
            value = ns[name]
            kind = type(value)
            # Don't call arbitrary __sizeof__, __len__ or repr hooks.
            sized = kind in (str, bytes, bytearray, list, tuple, dict, set, frozenset)
            page.append(
                {
                    "length": len(value) if sized else None,
                    "name": name[:128],
                    "name_truncated": len(name) > 128,
                    "shallow_bytes": sys.getsizeof(value) if sized else None,
                    "type": kind.__name__[:128],
                }
            )
        end = offset + len(page)
        return {"next": end if end < len(names) else None, "total": len(names), "variables": page}

    def collect(self, *names: str, outputs: bool = False, apply: bool = False) -> dict[str, Any]:
        """Preview or release selected user bindings, never files or committed state."""
        ns = self.shell.user_ns
        if type(outputs) is not bool or type(apply) is not bool:
            raise ValueError("outputs and apply must be booleans")
        if any(not self._is_user_name(name) or name not in ns for name in names):
            raise ValueError("select existing user variables only")
        selected = sorted(set(names))
        if apply:
            for name in selected:
                del ns[name]
            if outputs:
                # store_history=False uses slot zero, which IPython's flush skips.
                if 0 in ns.get("_oh", {}) and "_0" in ns and ns["_0"] is ns["_oh"][0]:
                    ns.pop("_0")
                    self.shell.user_ns_hidden.pop("_0", None)
                self.shell.displayhook.flush()
            gc.collect()
        return {"applied": apply, "names": selected, "outputs": outputs}

    def execute(self, request: dict[str, Any]) -> dict[str, Any]:
        max_events = int(request["max_events"])
        max_output_chars = int(request["max_output_chars"])
        artifact_enabled = bool(request["artifact_enabled"])
        broker_enabled = bool(request.get("broker_enabled", False))
        wire_stdin = sys.stdin
        wire_stdout = sys.stdout
        events: list[dict[str, Any]] = []
        artifacts: list[dict[str, str]] = []
        dropped = False
        completion = []
        completion_invalid = [False]
        active = [True]

        def add(event: dict[str, Any], *, force: bool = False) -> None:
            nonlocal dropped
            if len(events) >= max_events - 1:
                dropped = True
                if not force:
                    return
                if events:
                    events.pop()
            events.append(event)

        def progress(
            message: str,
            *,
            completed: int | None = None,
            total: int | None = None,
        ) -> None:
            text = str(message)
            data: dict[str, Any] = {"message": text[:2048]}
            if completed is not None:
                data["completed"] = completed
            if total is not None:
                data["total"] = total
            add({"kind": "progress", "data": data, "truncated": len(text) > 2048})

        def display(value: Any, media_type: str = "application/json") -> None:
            try:
                portable = _bounded_display_data(value)
                data: dict[str, Any] = {"media_type": media_type, "value": portable}
            except (TypeError, ValueError):
                data = {"media_type": "text/plain", "value": "<display payload excluded>"}
            add({"kind": "display", "data": data})

        @_host_callback
        def artifact(
            name: str,
            content: str | bytes,
            media_type: str = "application/octet-stream",
        ) -> dict[str, Any]:
            if not artifact_enabled:
                raise RuntimeError("no host artifact sink is configured")
            payload = content.encode("utf-8") if isinstance(content, str) else bytes(content)
            if len(payload) > 1_048_576:
                raise RuntimeError("artifact payload exceeds 1048576 bytes")
            if len(artifacts) >= max_events - 2:
                raise RuntimeError("artifact event limit exceeded")
            index = len(artifacts)
            artifacts.append(
                {
                    "name": str(name),
                    "media_type": str(media_type),
                    "content_base64": base64.b64encode(payload).decode("ascii"),
                }
            )
            add({"kind": "artifact", "artifact_index": index})
            return {"artifact_index": index}

        @_host_callback
        def broker(value: Any) -> Any:
            if not broker_enabled:
                raise RuntimeError("no host broker is configured")
            payload = _portable_value(
                value, max_bytes=65_536, size_error="broker request exceeds 65536 bytes"
            )
            encoded = canonical_json_bytes(payload)
            if len(encoded) > 65_536:
                raise RuntimeError("broker request exceeds 65536 bytes")
            wire_stdout.write(
                json.dumps(
                    {"broker_request": payload},
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                + "\n"
            )
            wire_stdout.flush()
            prepared_token: dict[str, Any] | None = None
            committed_receipt: dict[str, Any] | None = None
            while True:
                line = wire_stdin.readline()
                if not line:
                    raise RuntimeError("host broker response stream closed")
                response = json.loads(line)
                if not isinstance(response, dict):
                    raise RuntimeError("host broker response is not an object")
                if "rebind_prepare" in response:
                    frame = WorkspaceBrokerFrame.model_validate(
                        response["rebind_prepare"], strict=True
                    )
                    document = dict(frame.root)
                    if document["kind"] != "rebind_prepare":
                        raise RuntimeError("host rebind prepare frame kind changed")
                    token = dict(document["payload"]["token"])
                    if prepared_token is not None and prepared_token != token:
                        raise RuntimeError("host rebind prepare token changed")
                    prepared_token = token
                    add({"kind": "progress", "data": {"phase": "rebind_prepared"}})
                    continue
                if "broker_receipt" in response:
                    frame = WorkspaceBrokerFrame.model_validate(
                        response["broker_receipt"], strict=True
                    )
                    document = dict(frame.root)
                    if document["kind"] != "broker_receipt" or prepared_token is None:
                        raise RuntimeError("host broker receipt arrived before rebind prepare")
                    if (
                        document["attempt_id"] != prepared_token["successor_attempt_id"]
                        or document["attempt_fence"] != prepared_token["successor_attempt_fence"]
                        or document["cell_execution_id"] != prepared_token["cell_execution_id"]
                    ):
                        raise RuntimeError("host broker receipt authority changed")
                    receipt = dict(document["payload"])
                    if receipt["receipt_digest"] != prepared_token["settled_receipt_digest"]:
                        raise RuntimeError("host broker receipt settlement digest changed")
                    committed_receipt = receipt
                    continue
                if "rebind_commit" in response:
                    frame = WorkspaceBrokerFrame.model_validate(
                        response["rebind_commit"], strict=True
                    )
                    document = dict(frame.root)
                    if (
                        document["kind"] != "rebind_commit"
                        or prepared_token is None
                        or committed_receipt is None
                    ):
                        raise RuntimeError("host rebind commit has no prepared receipt")
                    token = dict(document["payload"]["token"])
                    if token != prepared_token:
                        raise RuntimeError("host rebind commit token changed")
                    ack_material = {
                        "token_digest": token["token_digest"],
                        "acknowledged_phase": "committed",
                        "worker_process_identity_digest": token["worker_process_identity_digest"],
                        "observed_workspace_revision": token["workspace_revision"],
                        "live_stack_resumed": True,
                    }
                    ack_payload = {
                        **ack_material,
                        "ack_digest": canonical_sha256(ack_material),
                    }
                    ack_document = {
                        "schema_version": "aar.workspace-broker-frame.v1",
                        "kind": "rebind_ack",
                        "direction": "worker_to_supervisor",
                        "committed": False,
                        "operation": document["operation"],
                        "attempt_id": document["attempt_id"],
                        "attempt_fence": document["attempt_fence"],
                        "workspace": document["workspace"],
                        "workspace_generation": document["workspace_generation"],
                        "workspace_revision": document["workspace_revision"],
                        "cell_execution_id": document["cell_execution_id"],
                        "frame_sequence": int(document["frame_sequence"]) + 1,
                        "broker_call_ordinal": None,
                        "deadline_unix_ms": document["deadline_unix_ms"],
                        "payload": ack_payload,
                        "payload_digest": canonical_sha256(ack_payload),
                        "payload_bytes": len(canonical_json_bytes(ack_payload)),
                    }
                    acknowledgement = WorkspaceBrokerFrame.model_validate(ack_document, strict=True)
                    wire_stdout.write(
                        json.dumps(
                            {"rebind_ack": dict(acknowledgement.root)},
                            ensure_ascii=False,
                            separators=(",", ":"),
                        )
                        + "\n"
                    )
                    wire_stdout.flush()
                    observation = dict(committed_receipt["observation"])
                    outcome = observation.get("outcome")
                    ticket_state = (
                        "settled_success"
                        if outcome == "succeeded"
                        else (
                            "cancelled_certain"
                            if outcome in {"cancelled", "canceled", "cancelled_certain"}
                            else "settled_failure"
                        )
                    )
                    add({"kind": "progress", "data": {"phase": "broker_resumed"}})
                    return {
                        "ticket_id": token["ticket_id"],
                        "ticket_state": ticket_state,
                        "observation": observation,
                        "receipt_digest": committed_receipt["receipt_digest"],
                    }
                if "broker_error" in response:
                    error = response["broker_error"]
                    raise RuntimeError(
                        f"host broker failed: {error.get('type')}: {error.get('message')}"
                    )
                if "broker_response" not in response:
                    raise RuntimeError("host broker response payload is missing")
                add({"kind": "progress", "data": {"phase": "broker_resumed"}})
                return response["broker_response"]

        @_host_callback
        def query(prompt: str) -> str:
            """Ask the admitted host model about one selected slice, returning plain text."""
            if not active[0] or not isinstance(prompt, str) or not prompt.strip():
                raise ValueError("aar_query requires a nonempty prompt in the current cell")
            receipt = broker({"query": prompt})
            observation = receipt["observation"]
            if receipt["ticket_state"] != "settled_success" or observation["kind"] != "model":
                raise RuntimeError("model subquery has no successful receipt")
            value = json.loads(observation["output_text"])
            if not isinstance(value, dict) or set(value) != {"answer"} or not isinstance(
                value["answer"], str
            ):
                raise ValueError("model subquery must return a JSON object with one string answer")
            return value["answer"]

        @_host_callback
        def complete(output: Any, named_artifacts: Any = None) -> None:
            "Propose completion after commit; artifacts map names to (content, media type)."
            if not active[0]:
                raise RuntimeError("completion helper belongs to an earlier cell")
            if completion or completion_invalid[0]:
                completion_invalid[0] = True
                raise RuntimeError("multiple completion requests in one cell")
            completion_invalid[0] = True
            value = _portable_value(
                output,
                max_bytes=65_536,
                size_error="completion output exceeds portable result limit",
            )
            if len(canonical_json_bytes(value)) > 65_536:
                raise RuntimeError("completion output exceeds portable result limit")
            if named_artifacts is None:
                named_artifacts = {}
            if not isinstance(named_artifacts, dict):
                raise TypeError("named_artifacts must be a mapping")
            # Artifact intents cannot be silently discarded with optional events.
            # Reserve every selection before appending any payload; retain the
            # existing final-event slot and fail explicitly when it cannot fit.
            if len(events) + len(named_artifacts) > max_events - 1:
                raise RuntimeError("completion artifact event capacity exceeded")
            names = []
            for name, entry in named_artifacts.items():
                if (
                    not isinstance(name, str)
                    or not isinstance(entry, (tuple, list))
                    or len(entry) != 2
                ):
                    raise TypeError("artifact requires name and (content, media_type)")
                content, media_type = entry
                if not isinstance(content, (str, bytes)) or not isinstance(media_type, str):
                    raise TypeError("artifact requires str or bytes and media type")
                artifact(name, content, media_type)
                names.append(name)
            completion.append({"output": value, "names": names})
            completion_invalid[0] = False

        def publish(data: Any = None, **_kwargs: Any) -> None:
            add(
                {
                    "kind": "display",
                    "data": {"mime_bundle": _bounded_display_data(dict(data or {}))},
                }
            )

        reserved = {
            "aar_context": ContextStore,
            "aar_query": query,
            "aar_vars": self.variables,
            "aar_gc": self.collect,
            "aar_artifact": artifact,
            "aar_complete": complete,
            "aar_broker": broker,
            "aar_display": display,
            "aar_progress": progress,
        }
        sentinel = object()
        previous = {name: self.shell.user_ns.get(name, sentinel) for name in reserved}
        self.shell.user_ns.update(reserved)
        add({"kind": "progress", "data": {"phase": "started"}})
        remaining = [max_output_chars]
        stdout = _BoundedStream(remaining)
        stderr = _BoundedStream(remaining)
        original_publish = self.shell.display_pub.publish
        try:
            self.shell.display_pub.publish = publish
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = self.shell.run_cell(
                    str(request["code"]),
                    store_history=False,
                    silent=False,
                )
        finally:
            active[0] = False
            self.shell.display_pub.publish = original_publish
            for name, prior in previous.items():
                if prior is sentinel:
                    self.shell.user_ns.pop(name, None)
                else:
                    self.shell.user_ns[name] = prior

        for kind, stream in (("stdout", stdout), ("stderr", stderr)):
            text = stream.text
            if stream.truncated:
                dropped = True
            if text:
                add({"kind": kind, "text": text, "truncated": stream.truncated})

        error = result.error_before_exec or result.error_in_exec
        if error is None and completion_invalid[0]:
            error = _HostCallbackError("invalid or ambiguous completion request")
        status = "failed" if error is not None else "succeeded"
        if error is not None:
            add(
                {
                    "kind": "exception",
                    "data": {
                        "type": type(error.__cause__).__name__
                        if isinstance(error, _HostCallbackError)
                        else type(error).__name__,
                        "message": str(error)[:2_048],
                        "origin": "host_control"
                        if isinstance(error, _HostCallbackError)
                        else "user_code",
                    },
                },
                force=True,
            )
        portable_result = None
        excluded_reason = None
        if status == "succeeded" and result.result is not None:
            try:
                portable_result = _portable_value(
                    result.result,
                    max_bytes=65_536,
                    size_error="portable result exceeds 65536 bytes",
                )
                if len(canonical_json_bytes(portable_result)) > 65_536:
                    raise _PortableValueError("portable result exceeds 65536 bytes")
            except _PortableValueError as error:
                portable_result = None
                excluded_reason = str(error)
        finish: dict[str, Any] = {"phase": "finished", "status": status}
        if dropped:
            finish["events_truncated"] = True
        if len(events) < max_events:
            events.append({"kind": "progress", "data": finish, "truncated": dropped})
        else:
            # Capacity one retains the original exception plus terminal metadata.
            events[-1]["data"].update(finish)
            events[-1]["truncated"] = True
        return {
            "ok": True,
            "status": status,
            "result": portable_result,
            "result_excluded_reason": excluded_reason,
            "events": events,
            "artifacts": artifacts,
            "completion": completion[0]
            if status == "succeeded" and completion and not completion_invalid[0]
            else None,
        }

    def inspect(self) -> list[dict[str, Any]]:
        return [
            PlainPythonWorkspaceBackend._variable_summary(name, value).model_dump(mode="json")
            for name, value in sorted(self.shell.user_ns.items())
            if self._is_user_name(name)
        ]

    def checkpoint(self, policy: dict[str, int]) -> dict[str, list[dict[str, Any]]]:
        values: list[dict[str, Any]] = []
        exclusions: list[dict[str, Any]] = []
        consumed_bytes = 0
        containers: set[int] = set()
        for name, value in sorted(self.shell.user_ns.items()):
            if not self._is_user_name(name):
                continue
            if len(values) >= int(policy["max_values"]):
                exclusions.append(self._exclusion(name, value, "checkpoint value limit exceeded"))
                continue
            try:
                portable = _portable_value(
                    value,
                    max_depth=int(policy["max_depth"]),
                    max_collection_items=int(policy["max_collection_items"]),
                    max_bytes=int(policy["max_bytes"]) - consumed_bytes,
                    checkpoint_containers=containers,
                )
                encoded = canonical_json_bytes(portable)
                if consumed_bytes + len(encoded) > int(policy["max_bytes"]):
                    raise _PortableValueError("checkpoint byte limit exceeded")
                consumed_bytes += len(encoded)
                values.append({"name": name, "value": portable})
            except _PortableValueError as error:
                exclusions.append(self._exclusion(name, value, str(error)))
        return {"values": values, "exclusions": exclusions}

    @staticmethod
    def _exclusion(name: str, value: Any, reason: str) -> dict[str, str]:
        return {
            "name": name,
            "type_name": type(value).__name__[:128],
            "reason": reason[:256],
        }

    def restore(self, values: list[dict[str, Any]]) -> None:
        for name in tuple(self.shell.user_ns):
            if self._is_user_name(name):
                self.shell.user_ns.pop(name, None)
        for item in values:
            self.shell.user_ns[str(item["name"])] = item["value"]


def main() -> int:
    # The parent always uses UTF-8 JSON lines. Isolated Python ignores PYTHONIOENCODING
    # and can otherwise decode a Windows pipe using the user's legacy code page.
    for stream in (sys.stdin, sys.stdout):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="strict")
    worker = _Worker()
    _write({"ok": True, "ready": True, "ipython_version": IPython.__version__})
    for line in sys.stdin:
        should_close = False
        try:
            request = json.loads(line)
            response = worker.dispatch(request)
            should_close = bool(response.pop("closing", False))
        except BaseException as error:
            response = {
                "ok": False,
                "error_type": type(error).__name__,
                "message": str(error)[:2_048],
            }
        _write(response)
        if should_close:
            break
    InteractiveShell.clear_instance()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
