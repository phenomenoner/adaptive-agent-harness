# Adaptive Agent Harness v0.7.0a0

Keep an intermediate dataset in IPython while you explore it. Save a version for
tomorrow, reopen it by digest, and bring just the relevant lines back to the agent.

Target source reference: `phenomenoner/adaptive-agent-harness@v0.7.0a0`.

## Try it locally

From the tagged source, run `uv run --locked python examples/recall.py`.
The [example](../examples/recall.py) opens the store in a different process from
the writer. It recovers `refund=42` from 1,200,009 characters of synthetic input.
No provider, model key or long-running server is required for this example.

## Changes

- **Recall selected variables.** Store text and portable JSON in a private SQLite file.
  Look up a name, confirm its digest, find text across compressed blocks, or read a
  Unicode slice. Project stores default to 64 MiB of distinct uncompressed payloads
  and 1,024 names. Identical contents share blocks.
- **Manage memory and disk separately.** `aar_vars` lists live bindings and `aar_gc`
  previews their removal. Workers disable IPython's disk history. Pinned values survive
  collection. Set a lifetime for temporary results. Preview them with `store.collect()`
  or inspect idle projects with `aar-admin context gc --root` and an absolute directory.
  Collection never prunes operation journals or checkpoints.
- **Use bounded model queries from Python.** In a host-authorized native workbench,
  `aar_query` can ask a child question about selected evidence and return the answer
  to the running cell. The host handles each request and accounts for it alongside
  planner turns and corrections. Recursion stops after one level of child calls.
- **Resume work with evidence.** Multi-cell jobs keep distinct broker calls. Large
  observations have bounded previews. Committed state is checked before a planner
  resumes. A checkpoint that would split a shared list, reorder a dictionary or
  drop a subclass's behavior cannot resume automatically. Unresolved check reminders
  follow the operation across verified restarts.
- **Install side by side.** `aar-codex-setup --instance-dir` prepares a dedicated
  runtime and a marketplace bound to its launcher. Three skills cover large inputs,
  runtime operations and code investigation. Windows worker pipes use UTF-8. Snapshot
  creation protects existing target files on Windows.
- **Restart on Linux and WSL.** A terminated supervisor can remain visible in
  `/proc` until its parent collects the exit status. The launcher now distinguishes
  that state from a live owner and refuses replacement if other threads may remain.

## Compatibility

Python 3.11–3.14, MCP v9 with 38 tools and operation skill `0.12.0`. Use a clean install
with a fresh private directory. Keep prior runtime roots intact. See
[Codex setup](CODEX-INSTALL.md), [long-context examples](LONG-CONTEXT.md) and
[host compatibility](../HOST-COMPATIBILITY.md). The local Codex profile does not
configure a model provider. Host-run calls require their own credentials, authority,
budgets and verification.

IPython runs with its process permissions. Use trusted code and storage. The context
store provides compression and checksums, with no encryption. A saved reference does
not keep an expiring value alive. Review the project directory and scope before
using `--apply`.

## How to verify this alpha

The [release contract](../profiles/release-status-v1.json) describes expected behavior.
This source file does not claim that publication occurred. Verify the target tag, GitHub prerelease
and `adaptive-agent-runtime-v0.7.0a0-release-receipt.json` together on
[GitHub](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0).
The receipt identifies source, artifacts, checksums, CI and the scope of executed checks.
A null field means that evidence is unavailable for the specified claim.

Local examples and scripted model responses exercise storage and orchestration.
This release contract does not establish model quality, repeatable cost savings,
general production readiness, PyPI publication or official Plugin Directory approval.
