# Adaptive Agent Harness

**Gardez les données pour la prochaine question.**

Adaptive Agent Harness (AAR) est un environnement d’exécution Python open source pour les agents d’IA qui traitent de longs contextes. Conservez les variables dans IPython et enregistrez du texte ou du JSON pour y revenir dans une autre session.

[**Site du projet**](https://phenomenoner.github.io/adaptive-agent-harness/fr/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · fr · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Un remboursement parmi plus d’un million de caractères](../assets/long-context.jpg)

## Un remboursement parmi plus d’un million de caractères

Le processus qui écrit les données de synthèse se termine. Un autre processus retrouve 9 caractères sur 1 200 009, sans clé de modèle.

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

Dans l’atelier RLM, le modèle principal écrit du code IPython et interroge des extraits avec `aar_query`. Un seul niveau de sous-requêtes est possible. La planification, les corrections et les sous-requêtes se partagent le quota d’appels. L’hôte doit autoriser séparément la route du modèle.

Listez les variables avec `aar_vars()` et prévisualisez la libération avec `aar_gc("draft")`. Chaque projet accepte par défaut 64 Mio de données distinctes avant compression et 1 024 noms. Seuls les noms associés à `ttl_seconds` expirent. Vérifiez la sélection avec `collect()`.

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

Exécutez Python dans un environnement isolé et de confiance. Les données sont conservées en clair. Pour une nouvelle installation, choisissez un répertoire privé, vérifiez et appliquez les commandes proposées, puis relancez la configuration.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Redémarrez Codex Desktop si le reçu de configuration indique `restart_required: true`. Après l’application manuelle, conservez le reçu `restart_required_after_manual_apply: true`. Un reçu no-op ultérieur contenant `restart_required: false` n’annule pas l’obligation de redémarrer. Appelez ensuite `aar_capabilities` dans une nouvelle tâche.

> Avec $aar-ipython-rlm-long-context, compte les remboursements par région et garde le tableau filtré pour la prochaine question.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Là où il excelle

- à la **recherche dans de longs documents** — rechercher, découper, comparer et synthétiser récursivement les éléments de preuve
- à l’**investigation de bases de code** — conserver ensembles de symboles, chemins d’appels, preuves de tests et changements candidats
- à l’**analyse de données** — passer de questions en langage naturel à des opérations DataFrame

## Contribuer

Les issues, pull requests ciblées, rapports de compatibilité et fixtures d’échec reproductibles sont les bienvenus. Veuillez d’abord lire [CONTRIBUTING.md](../../CONTRIBUTING.md) et [SECURITY.md](../../SECURITY.md).
