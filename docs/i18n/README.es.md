# Adaptive Agent Harness

**Conserva los datos y haz la siguiente pregunta.**

Adaptive Agent Harness (AAR) es un entorno de ejecución de Python de código abierto para agentes de IA que trabajan con contextos largos. Mantén variables en IPython y guarda texto o JSON para consultarlo en otra sesión.

[**Sitio web**](https://phenomenoner.github.io/adaptive-agent-harness/es/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · es · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Una devolución entre más de un millón de caracteres](../assets/long-context.jpg)

## Una devolución entre más de un millón de caracteres

El proceso que escribe los datos sintéticos termina. Otro proceso recupera 9 caracteres de un total de 1.200.009. El ejemplo funciona sin clave de modelo.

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

En el entorno RLM, el modelo principal escribe código IPython y usa `aar_query` para consultar fragmentos seleccionados. Se admite un nivel de subconsultas. La planificación, las correcciones y las subconsultas comparten el límite de llamadas. El sistema anfitrión autoriza la ruta del modelo por separado.

Inspecciona las variables con `aar_vars()` y revisa qué se liberaría con `aar_gc("draft")`. Cada proyecto admite por defecto 64 MiB de datos sin comprimir ni duplicados y 1.024 nombres. Solo caducan los nombres con `ttl_seconds`. Revisa los candidatos con `collect()`.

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

Ejecuta Python en un entorno aislado y de confianza. Los datos se guardan sin cifrar. Para una instalación nueva usa un directorio privado, revisa y aplica los comandos que se muestran y repite el comando de configuración.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Reinicia Codex Desktop si el recibo de configuración indica `restart_required: true`. Conserva, tras la aplicación manual, el recibo `restart_required_after_manual_apply: true`. Un recibo posterior sin cambios con `restart_required: false` no puede borrar la obligación de reiniciar. Después, llama a `aar_capabilities` en una tarea nueva.

> Usa $aar-ipython-rlm-long-context para contar las devoluciones por región y conservar la tabla filtrada para otra consulta.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Dónde destaca

- **investigación de documentos largos** — buscar, fragmentar, comparar y sintetizar evidencias de forma recursiva
- **investigación de bases de código** — conservar conjuntos de símbolos, rutas de llamadas, evidencias de pruebas y cambios candidatos
- **análisis de datos** — pasar de preguntas en lenguaje natural a operaciones con DataFrame

## Contribuir

Se agradecen los issues, los pull requests centrados, los informes de compatibilidad y los fixtures reproducibles de fallos. Lee primero [CONTRIBUTING.md](../../CONTRIBUTING.md) y [SECURITY.md](../../SECURITY.md).
