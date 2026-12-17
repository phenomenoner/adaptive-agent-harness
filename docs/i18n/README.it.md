# Adaptive Agent Harness

**Conserva i dati per la prossima domanda.**

Adaptive Agent Harness (AAR) è un ambiente di esecuzione Python open source per agenti di IA che lavorano con contesti lunghi. Mantieni le variabili in IPython e salva testo o JSON da consultare in un’altra sessione.

[**Sito del progetto**](https://phenomenoner.github.io/adaptive-agent-harness/it/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · it · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Un rimborso tra oltre un milione di caratteri](../assets/long-context.jpg)

## Un rimborso tra oltre un milione di caratteri

Terminato il processo che scrive i dati sintetici, un altro processo recupera 9 caratteri su 1.200.009. L’esempio funziona senza chiavi per il modello.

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

Nell’ambiente RLM il modello principale scrive codice IPython e usa `aar_query` per interrogare il modello su estratti selezionati. È previsto un livello di sottoquery. Pianificazione, correzioni e sottoquery condividono il limite di chiamate. L’host autorizza separatamente il percorso del modello.

Elenca le variabili con `aar_vars()` e verifica cosa verrebbe liberato con `aar_gc("draft")`. Per ogni progetto il limite predefinito è di 64 MiB di dati unici prima della compressione e 1.024 nomi. Scadono solo i nomi con `ttl_seconds`. Usa `collect()` per l’anteprima.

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

Esegui Python in un ambiente isolato e affidabile. I dati sono in chiaro. Per una nuova installazione scegli una cartella privata, verifica e applica i comandi suggeriti e ripeti la configurazione.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Riavvia Codex Desktop se la ricevuta di configurazione indica `restart_required: true`. Dopo l’applicazione manuale, conserva la ricevuta `restart_required_after_manual_apply: true`. Una ricevuta no-op successiva con `restart_required: false` non annulla l’obbligo di riavvio. Poi chiama `aar_capabilities` in una nuova attività.

> Usa $aar-ipython-rlm-long-context per contare i rimborsi per regione e conserva la tabella filtrata per la prossima domanda.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Dove dà il meglio

- **ricerca su documenti lunghi** — cercare, suddividere, confrontare e sintetizzare ricorsivamente le evidenze
- **indagine su basi di codice** — conservare insiemi di simboli, percorsi di chiamata, evidenze dei test e modifiche candidate
- **analisi dei dati** — passare da domande in linguaggio naturale a operazioni DataFrame

## Contribuire

Issue, pull request mirate, rapporti di compatibilità e fixture di errore riproducibili sono benvenuti. Leggi prima [CONTRIBUTING.md](../../CONTRIBUTING.md) e [SECURITY.md](../../SECURITY.md).
