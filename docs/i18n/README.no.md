# Adaptive Agent Harness

**Behold dataene til neste spørsmål.**

Adaptive Agent Harness (AAR) er et kjøremiljø med åpen kildekode for KI-agenter som behandler lang kontekst i Python. Behold variabler i IPython og lagre tekst eller JSON som du kan hente i en ny økt.

[**Prosjektets nettsted**](https://phenomenoner.github.io/adaptive-agent-harness/no/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · no · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Én refusjon blant over en million tegn](../assets/long-context.jpg)

## Én refusjon blant over en million tegn

Når prosessen som skriver de syntetiske dataene er avsluttet, henter en annen prosess 9 tegn av 1 200 009. Eksemplet krever ingen modellnøkkel.

```sh
git clone --depth 1 --branch v0.7.0a0 https://github.com/phenomenoner/adaptive-agent-harness.git
cd adaptive-agent-harness
uv run --locked python examples/recall.py
```

```text
Stored 1,200,009 characters. Writer exited.
Recovered 9 characters: refund=42
```

[examples/recall.py](../../examples/recall.py) · [ContextStore](../../src/aar/context.py)

## IPython + Recursive Language Models (RLM)

I RLM-arbeidsområdet skriver hovedmodellen IPython-kode og bruker `aar_query` til å stille spørsmål om utvalgte utdrag. Det er støtte for ett nivå med delspørsmål. Planlegging, rettelser og delspørsmål deler samme grense for antall kall. Verten må godkjenne modelltilgangen separat.

Vis variablene med `aar_vars()` og se hva som vil bli frigjort med `aar_gc("draft")`. Standardgrensene per prosjekt er 64 MiB unike data før komprimering og 1 024 navn. Bare navn med `ttl_seconds` utløper. Bruk `collect()` for å forhåndsvise dem.

```python
from aar.context import ContextStore

store = ContextStore("orders.sqlite3")
ref = store.put("orders-v1", "ok\n" * 400_000 + "refund=42", ttl_seconds=3600)
i = store.find("orders-v1", "refund=", digest=ref)
assert i >= 0
print(store.slice("orders-v1", i, i + 80, digest=ref))  # refund=42
```

[IPython / RLM](../LONG-CONTEXT.md) · [Recursive Language Models](https://arxiv.org/abs/2512.24601) · [MCP](https://modelcontextprotocol.io/)

## Codex App

Kjør Python i et isolert miljø du stoler på. Dataene lagres ukryptert. Ved ny installasjon velger du en privat mappe, sjekker og utfører de foreslåtte kommandoene og kjører oppsettet på nytt.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Start Codex Desktop på nytt hvis oppsettskvitteringen viser `restart_required: true`. Ta vare på kvitteringen `restart_required_after_manual_apply: true` etter manuell anvendelse. En senere no-op-kvittering med `restart_required: false` opphever ikke kravet om omstart. Kall deretter `aar_capabilities` i en ny oppgave.

> Bruk $aar-ipython-rlm-long-context til å telle refusjoner per region, og behold den filtrerte tabellen til neste spørsmål.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Hvor det passer best

- **forskning i lange dokumenter** — søke, dele opp, sammenligne og syntetisere evidens rekursivt
- **undersøkelser av kodebaser** — beholde symbolsett, kallstier, testbevis og kandidatendringer
- **dataanalyse** — gå mellom spørsmål i naturlig språk og DataFrame-operasjoner

## Bidra

Issues, fokuserte pull requests, kompatibilitetsrapporter og reproduserbare feil-fixtures er velkomne. Les [CONTRIBUTING.md](../../CONTRIBUTING.md) og [SECURITY.md](../../SECURITY.md) først.
