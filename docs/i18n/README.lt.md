# Adaptive Agent Harness

**Išsaugokite duomenis kitam klausimui.**

„Adaptive Agent Harness“ (AAR) yra atvirojo kodo „Python“ vykdymo aplinka DI agentams, dirbantiems su ilgu kontekstu. „IPython“ išlaiko kintamuosius, o išsaugotą tekstą arba JSON galima perskaityti kitame seanse.

[**Projekto svetainė**](https://phenomenoner.github.io/adaptive-agent-harness/lt/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · lt · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Vienas pinigų grąžinimas tarp daugiau nei milijono ženklų](../assets/long-context.jpg)

## Vienas pinigų grąžinimas tarp daugiau nei milijono ženklų

Pasibaigus sintetinius duomenis įrašiusiam procesui, kitas procesas iš 1 200 009 ženklų nuskaito 9. Pavyzdžiui nereikia modelio API rakto.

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

RLM aplinkoje pagrindinis modelis rašo „IPython“ kodą ir per `aar_query` pateikia klausimus apie pasirinktus fragmentus. Leidžiamas vienas antrinių užklausų lygis. Planavimui, pataisoms ir antrinėms užklausoms taikomas bendras iškvietimų limitas. Prieigą prie modelio atskirai suteikia pagrindinė sistema.

`aar_vars()` parodo kintamuosius, o `aar_gc("draft")` leidžia peržiūrėti, kas būtų pašalinta. Numatytosios projekto ribos yra 64 MiB unikalių duomenų prieš glaudinimą ir 1 024 vardai. Galiojimas baigiasi tik nustačius `ttl_seconds`. Peržiūrai naudokite `collect()`.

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

„Python“ leiskite patikimoje izoliuotoje aplinkoje. Duomenys nešifruojami. Naujam diegimui pasirinkite privatų katalogą, patikrinkite ir įvykdykite parodytas komandas, tada pakartokite sąrankos komandą.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Perkraukite Codex Desktop, jei sąrankos kvite nurodyta `restart_required: true`. Po rankinio pritaikymo išsaugokite kvitą `restart_required_after_manual_apply: true`. Vėlesnis no-op kvitas su `restart_required: false` nepanaikina būtinybės paleisti iš naujo. Tada naujoje užduotyje iškvieskite `aar_capabilities`.

> Naudodamas $aar-ipython-rlm-long-context suskaičiuok pinigų grąžinimus pagal regioną ir palik filtruotą lentelę kitam klausimui.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Kur jis ypač praverčia

- **ilgų dokumentų tyrimui** — paieškai, skaidymui, lyginimui ir rekursiniam įrodymų sintezavimui
- **kodų bazės tyrimui** — simbolių rinkiniams, iškvietimų keliams, testų įrodymams ir kandidatiniams pakeitimams išlaikyti
- **duomenų analizei** — pereiti nuo klausimų natūraliąja kalba prie DataFrame operacijų

## Prisidėjimas

Laukiame problemų, kryptingų pull request'ų, suderinamumo ataskaitų ir atkuriamų gedimų fikstūrų. Pirmiausia perskaitykite [CONTRIBUTING.md](../../CONTRIBUTING.md) ir [SECURITY.md](../../SECURITY.md).
