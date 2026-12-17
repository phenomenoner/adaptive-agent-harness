# Adaptive Agent Harness

**Daten behalten. Weiterfragen.**

Adaptive Agent Harness (AAR) ist eine quelloffene Python-Laufzeit für KI-Agenten mit langen Kontexten. Variablen bleiben in IPython verfügbar. Ausgewählte Texte und JSON-Daten lassen sich in späteren Sitzungen erneut abfragen.

[**Projektwebsite**](https://phenomenoner.github.io/adaptive-agent-harness/de/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · de · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Eine Erstattung in über einer Million Zeichen finden](../assets/long-context.jpg)

## Eine Erstattung in über einer Million Zeichen finden

Nachdem der Schreibprozess beendet ist, liest ein zweiter Prozess 9 von 1.200.009 Zeichen aus synthetischen Daten. Das Beispiel benötigt keinen Modellschlüssel.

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

In der RLM-Arbeitsumgebung schreibt das Hauptmodell IPython-Code und befragt über `aar_query` ein Modell zu ausgewählten Ausschnitten. Eine Ebene von Unteranfragen ist möglich. Planung, Korrekturen und Unteranfragen teilen sich ein Aufruflimit. Der Host muss den Modellzugang gesondert freigeben.

Mit `aar_vars()` lassen sich Variablen auflisten. `aar_gc("draft")` zeigt die geplante Freigabe. Pro Projekt stehen standardmäßig 64 MiB für eindeutige unkomprimierte Daten und 1.024 Namen bereit. Nur Namen mit `ttl_seconds` laufen ab. `collect()` zeigt eine Vorschau.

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

Python sollte in einer vertrauenswürdigen, isolierten Umgebung laufen. Der Speicher ist unverschlüsselt. Für eine Neuinstallation ein privates Verzeichnis wählen, die angezeigten Befehle prüfen und ausführen und den Einrichtungsbefehl wiederholen.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Starte Codex Desktop neu, wenn der Einrichtungsbeleg `restart_required: true` meldet. Bewahre nach der manuellen Anwendung den Beleg `restart_required_after_manual_apply: true` auf. Ein späterer No-op-Beleg mit `restart_required: false` hebt die Neustartpflicht nicht auf. Rufe anschließend `aar_capabilities` in einer neuen Aufgabe auf.

> Zähle mit $aar-ipython-rlm-long-context die Erstattungen pro Region und behalte die gefilterte Tabelle für meine nächste Frage.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Wo es besonders stark ist

- **Recherche in langen Dokumenten** — Evidenz suchen, zuschneiden, vergleichen und rekursiv synthetisieren
- **Untersuchung von Codebasen** — Symbolmengen, Aufrufpfade, Testevidenz und mögliche Änderungen behalten
- **Datenanalyse** — zwischen Fragen in natürlicher Sprache und DataFrame-Operationen wechseln

## Mitwirken

Issues, fokussierte Pull Requests, Kompatibilitätsberichte und reproduzierbare Fehler-Fixtures sind willkommen. Lies bitte zuerst [CONTRIBUTING.md](../../CONTRIBUTING.md) und [SECURITY.md](../../SECURITY.md).
