# Adaptive Agent Harness

**Uchovejte data pro další otázku.**

Adaptive Agent Harness (AAR) je open source běhové prostředí Pythonu pro AI agenty pracující s dlouhým kontextem. Proměnné zůstávají v IPythonu a uložený text nebo JSON můžete načíst v další relaci.

[**Web projektu**](https://phenomenoner.github.io/adaptive-agent-harness/cs/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · cs · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Jedna vratka mezi více než milionem znaků](../assets/long-context.jpg)

## Jedna vratka mezi více než milionem znaků

Po ukončení procesu, který zapisuje syntetická data, načte jiný proces 9 znaků z 1 200 009. Příklad nepotřebuje klíč k modelu.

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

V prostředí RLM píše hlavní model kód pro IPython a pomocí `aar_query` se ptá na vybrané úryvky. Lze použít jednu úroveň dílčích dotazů. Plánování, opravy a dílčí dotazy sdílejí limit volání. Přístup k modelu povoluje hostitel zvlášť.

Pomocí `aar_vars()` zobrazíte proměnné. `aar_gc("draft")` ukáže, co se uvolní. Výchozí limit na projekt je 64 MiB jedinečných dat před kompresí a 1 024 názvů. Platnost vyprší jen u názvů s `ttl_seconds`. Náhled zobrazí `collect()`.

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

Python spouštějte v důvěryhodném izolovaném prostředí. Data se ukládají bez šifrování. Pro novou instalaci zvolte soukromý adresář, zkontrolujte a použijte vypsané příkazy a zopakujte nastavení.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Restartujte Codex Desktop, pokud potvrzení nastavení uvádí `restart_required: true`. Po ručním použití zachovejte potvrzení `restart_required_after_manual_apply: true`. Pozdější potvrzení bez změn s hodnotou `restart_required: false` nemůže povinnost restartu zrušit. Poté v nové úloze zavolejte `aar_capabilities`.

> Pomocí $aar-ipython-rlm-long-context spočítej vratky podle regionu a ponech filtrovanou tabulku pro další dotaz.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Kde vyniká

- **výzkum dlouhých dokumentů** — vyhledávat, vyřezávat, porovnávat a rekurzivně syntetizovat důkazy
- **zkoumání kódové základny** — uchovávat množiny symbolů, volací cesty, důkazy z testů a kandidátní změny
- **analýzu dat** — přecházet mezi otázkami v přirozeném jazyce a operacemi DataFrame

## Přispívání

Vítány jsou issues, zaměřené pull requesty, zprávy o kompatibilitě a reprodukovatelné fixture selhání. Nejprve si prosím přečtěte [CONTRIBUTING.md](../../CONTRIBUTING.md) a [SECURITY.md](../../SECURITY.md).
