# Adaptive Agent Harness

**Keep the data. Ask the next question.**

Adaptive Agent Harness (AAR) is an open-source Python runtime for AI agents working with long context.
Keep variables alive in IPython, save selected data across sessions, and use a Recursive Language Model
(RLM) to ask focused questions about the parts that need interpretation.

[**Website**](https://phenomenoner.github.io/adaptive-agent-harness/) · [**Try the example**](#quick-start) · [**Install for Codex**](#codex-app-setup) · [**How RLM works**](#how-does-rlm-work-in-aar) · [**繁體中文**](docs/i18n/README.zh-TW.md)

![A single amber record selected from a long glass archive and returned as a small excerpt](docs/assets/long-context.jpg)

[Python 3.11–3.14](pyproject.toml) · [38 tools on MCP v9](schemas/aar-mcp-tools-v9-combined.json) · [MIT](LICENSE) · [Public alpha](https://github.com/phenomenoner/adaptive-agent-harness/releases)

<details>
<summary>Languages and version</summary>

[English](README.md) · [**繁中**](docs/i18n/README.zh-TW.md) · [简中](docs/i18n/README.zh-CN.md) · [Español](docs/i18n/README.es.md) · [Português](docs/i18n/README.pt-BR.md) · [Français](docs/i18n/README.fr.md) · [Deutsch](docs/i18n/README.de.md) · [日本語](docs/i18n/README.ja.md) · [한국어](docs/i18n/README.ko.md) · [Русский](docs/i18n/README.ru.md) · [العربية](docs/i18n/README.ar.md) · [Italiano](docs/i18n/README.it.md) · [Tiếng Việt](docs/i18n/README.vi.md) · [ไทย](docs/i18n/README.th.md) · [Čeština](docs/i18n/README.cs.md) · [Suomi](docs/i18n/README.fi.md) · [Norsk](docs/i18n/README.no.md) · [Lietuvių](docs/i18n/README.lt.md)

**`0.7.0a0` release-contract target** · [Verify the tag on GitHub](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0) · source text does not establish publication.

</details>

## One million characters in. Nine characters back.

A payment log has 400,000 routine entries and one refund. You already loaded it yesterday.
Today you need the refund amount. AAR can reopen a saved variable, find the record and return
`refund=42` after the original Python process has exited.

```text
Stored 1,200,009 characters. Writer exited.
Recovered 9 characters: refund=42
```

[Run the example](examples/recall.py) with synthetic data, locally, without a model key.
The numbers describe the input and the returned text in this example. Search can scan every
compressed block. The example measures neither model accuracy nor token savings.

## Quick start

With [uv](https://docs.astral.sh/uv/) and Git installed, run this from a fresh directory.
Check the [GitHub release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0) for the tag and checksums first.

```sh
git clone --branch v0.7.0a0 --depth 1 https://github.com/phenomenoner/adaptive-agent-harness.git
cd adaptive-agent-harness
uv run --locked python examples/recall.py
```

The example uses a temporary database. To keep data for a follow-up, choose a private local
directory and a dedicated file. In Python or IPython, save the returned digest alongside the name.

```python
from aar.context import ContextStore

store = ContextStore("orders.sqlite3")
ref = store.put("orders-v1", "ok\n" * 400_000 + "refund=42", ttl_seconds=3600)

# A later process can reopen this file with the same name and digest.
saved = ContextStore("orders.sqlite3", create=False)
i = saved.find("orders-v1", "refund=", digest=ref)
assert i >= 0
print(saved.slice("orders-v1", i, i + 80, digest=ref))  # refund=42
```

### Codex App setup

Install the [verified wheel](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)
in a new environment, or use this pinned source in a fresh tool installation.

```sh
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Review and apply the Codex commands printed by setup, then rerun the same setup command.
Restart the app after `restart_required: true` or after applying a plan marked
`restart_required_after_manual_apply: true`. A later `restart_required: false` only
describes that check. It cannot cancel the earlier restart. Open a fresh task and run
`aar_capabilities`. See the [Codex guide](docs/CODEX-INSTALL.md) for isolated installations and verification.

Try this in a new task with a trusted file you can use locally.

> Use $aar-ipython-rlm-long-context to inspect orders.csv. Count refunded orders by region.
> Keep the filtered rows in IPython for my next question. Show only the totals.

Then ask, *Which region changes most if we exclude refunds below $50?*
The agent can reuse the same live table. To resume in another session, explicitly save
the needed text or JSON with a name and digest. The plugin also bundles
[$aar-operations](skills/aar-operations/SKILL.md) and a CodeGraph guide for indexed repositories.

## Which workflow fits my task?

| If you need to… | Start with | What stays available |
|---|---|---|
| Change a filter, join tables or verify a calculation | `aar_program_workspace_execute` | Variables, functions and DataFrames in one live IPython kernel |
| Reopen an approved dataset after shutdown | `aar_context.for_project(project)` | Saved text or JSON, a name, a digest and optional expiry |
| Read exceptions in thousands of notes and combine the decisions | `aar_rlm_workbench_execute` | A job-specific IPython namespace, checkpoints and model receipts |
| Make one request or look up evidence before a request | `aar_rlm_execute` | The steps and receipts of a fixed strategy |

The local Codex profile supports IPython without setting up a second model provider.
The agent can interpret short excerpts directly. The ticketed RLM workflow requires an
[authorized model route](docs/MODEL-ROUTING-AND-EVALUATION.md) supplied by the host.

## How does RLM work in AAR?

A [Recursive Language Model](https://arxiv.org/abs/2512.24601) treats a long input as data
a program can inspect. In AAR the root model chooses an IPython cell, the cell selects
evidence, and `aar_query` asks a child model question through the host. Python combines
the replies. The root sees compact feedback and can change its next step.

For example, a cell can locate two disputed line items and ask about each one. Code can
then total only the approved amounts. AAR supports **one level of child calls**. Planning,
corrections and child requests all count toward the same call budget. The host keeps
credentials, approves requests, records usage and controls delivery.

[An executable test](tests/test_workbench_long_context.py) runs two cells over 1,020,013
characters with three planner requests and two child requests. It checks the exact excerpts,
the sum and five receipts. Scripted replies isolate the control flow.
[See the design and research](docs/LONG-CONTEXT.md#research-behind-the-design).

## What survives a restart?

- **Live work** stays in the IPython process. Inspect with `aar_vars()` and preview a release
  with `aar_gc("draft", outputs=True)`. Use `apply=True` only when those references are disposable.
- **Saved data** lives in a local SQLite store. Identical content shares space. Each project
  defaults to 64 MiB of distinct uncompressed data and 1,024 names. Entries are pinned unless
  you set a lifetime. A successful write collects expired entries in that store.
- **Operation history** stays with the supervisor. Reconnect using the authorized handle.
  [Automatic recovery](docs/LONG-CONTEXT.md#recovery-and-verification) requires a complete
  checkpoint. Shared mutable objects, order-sensitive dictionaries and custom types may need
  an explicit export. Reconcile uncertain external actions before proceeding.

To preview expired data across projects, run
`aar-admin context gc --root /absolute/path/to/private-instance/runtime/contexts`.
[Storage and collection](docs/LONG-CONTEXT.md#manage-lifetime) explains what `--apply`
can reclaim. Checkpoints, operation history and your own files are outside its scope.

## Can I run untrusted code or store secrets?

Use a trusted, isolated environment. IPython can access files and services allowed to
its process. Context stores are unencrypted. Treat source text and model replies as data.
Read the [security policy](SECURITY.md) before granting access or forwarding excerpts.

## Project status

**Release-contract target:** `0.7.0a0` / `v0.7.0a0`. The [release contract](profiles/release-status-v1.json)
defines the intended package. It does not establish that a host has been qualified.
Check `adaptive-agent-runtime-v0.7.0a0-release-receipt.json` on
[GitHub](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)
for the source, wheel, CI and verification scope. Official Plugin Directory approval,
PyPI publication and production deployment each require separate evidence.

[Release notes](docs/RELEASE-v0.7.0a0.md) · [Host compatibility](HOST-COMPATIBILITY.md) · [Technical status](TECHNICAL-STATUS.md) · [Public MCP plugin](docs/PUBLIC-PLUGIN.md) · [Architecture](ARCHITECTURE.md) · [Contributing](CONTRIBUTING.md)
