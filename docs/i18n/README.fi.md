# Adaptive Agent Harness

**Säilytä tiedot seuraavaa kysymystä varten.**

Adaptive Agent Harness (AAR) on avoimen lähdekoodin Python-ajoympäristö pitkiä konteksteja käsitteleville tekoälyagenteille. Muuttujat säilyvät IPythonissa, ja tallennettua tekstiä tai JSON-tietoa voi käyttää toisessa istunnossa.

[**Projektin sivusto**](https://phenomenoner.github.io/adaptive-agent-harness/fi/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · fi · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Yksi hyvitys yli miljoonan merkin joukosta](../assets/long-context.jpg)

## Yksi hyvitys yli miljoonan merkin joukosta

Kun keinotekoisen aineiston kirjoittanut prosessi on päättynyt, toinen prosessi lukee 9 merkkiä 1 200 009 merkin joukosta. Esimerkki toimii ilman mallin API-avainta.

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

RLM-työtilassa päämalli kirjoittaa IPython-koodia ja tekee valittuja katkelmia koskevia alikyselyjä komennolla `aar_query`. Alikyselyjä voi tehdä yhden tason verran. Suunnittelu, korjaukset ja alikyselyt kuluttavat yhteistä kutsukiintiötä. Isäntä hyväksyy malliyhteyden erikseen.

Tutki muuttujia komennolla `aar_vars()` ja esikatsele vapautusta komennolla `aar_gc("draft")`. Projektin oletusrajat ovat 64 MiB yksilöllistä pakkaamatonta tietoa ja 1 024 nimeä. Vain nimet, joille on asetettu `ttl_seconds`, vanhenevat. Esikatsele komennolla `collect()`.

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

Käytä Pythonia luotetussa, eristetyssä ympäristössä. Tietoja ei salata. Valitse uudelle asennukselle yksityinen hakemisto, tarkista ja suorita ehdotetut komennot ja toista asetuskomento.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Käynnistä Codex Desktop uudelleen, jos asetusten kuitti ilmoittaa `restart_required: true`. Säilytä manuaalisen soveltamisen jälkeen kuitti `restart_required_after_manual_apply: true`. Myöhempi no-op-kuitti, jossa on `restart_required: false`, ei poista uudelleenkäynnistysvelvoitetta. Kutsu sen jälkeen `aar_capabilities` uudessa tehtävässä.

> Laske hyvitykset alueittain työkalulla $aar-ipython-rlm-long-context ja säilytä suodatettu taulukko jatkokysymystä varten.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Missä se loistaa

- **pitkien asiakirjojen tutkimiseen** — etsiä, rajata, vertailla ja syntetisoida evidenssiä rekursiivisesti
- **koodikannan tutkimiseen** — säilyttää symbolijoukot, kutsupolut, testievidenssin ja ehdotetut muutokset
- **data-analyysiin** — siirtyä luonnollisen kielen kysymysten ja DataFrame-operaatioiden välillä

## Osallistuminen

Issues, kohdennetut pull requestit, yhteensopivuusraportit ja toistettavat vikatestit ovat tervetulleita. Lue ensin [CONTRIBUTING.md](../../CONTRIBUTING.md) ja [SECURITY.md](../../SECURITY.md).
