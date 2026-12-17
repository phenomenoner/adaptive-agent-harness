# Adaptive Agent Harness

**Сохраните данные для следующего вопроса.**

Adaptive Agent Harness (AAR) — открытая среда выполнения Python для ИИ-агентов, работающих с длинным контекстом. Переменные остаются в IPython, а сохранённый текст или JSON можно прочитать в другом сеансе.

[**Сайт проекта**](https://phenomenoner.github.io/adaptive-agent-harness/ru/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · ru · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Как найти один возврат среди миллиона символов](../assets/long-context.jpg)

## Как найти один возврат среди миллиона символов

После завершения процесса записи другой процесс извлекает 9 символов из 1 200 009. Пример использует синтетические данные и не требует ключа модели.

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

В среде RLM основная модель пишет код IPython и через `aar_query` задаёт вопросы по выбранным фрагментам. Доступен один уровень вложенных запросов. Планирование, исправления и вложенные запросы расходуют общий лимит вызовов. Доступ к модели отдельно разрешает хост.

Посмотрите список переменных через `aar_vars()` и проверьте, что будет освобождено, через `aar_gc("draft")`. По умолчанию для проекта доступно 64 МиБ уникальных данных до сжатия и 1 024 имени. Срок хранения ограничен только для имён с `ttl_seconds`. Команда `collect()` показывает предварительный список.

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

Запускайте Python в доверенной изолированной среде. Хранилище не зашифровано. При новой установке укажите отдельный закрытый каталог, проверьте и выполните предложенные команды, затем повторите настройку.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Перезапустите Codex Desktop, если квитанция настройки содержит `restart_required: true`. После ручного применения сохраните квитанцию `restart_required_after_manual_apply: true`. Последующая no-op-квитанция с `restart_required: false` не отменяет необходимость перезапуска. Затем вызовите `aar_capabilities` в новой задаче.

> Используй $aar-ipython-rlm-long-context, чтобы посчитать возвраты по регионам и сохранить отфильтрованную таблицу для следующего вопроса.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Где это особенно полезно

- **исследования длинных документов** — поиска, нарезки, сравнения и рекурсивного синтеза свидетельств
- **исследования кодовой базы** — сохранения наборов символов, путей вызовов, свидетельств тестов и кандидатных изменений
- **анализа данных** — перехода между вопросами на естественном языке и операциями DataFrame

## Участие в проекте

Мы приветствуем issues, целевые pull request'ы, отчёты о совместимости и воспроизводимые фикстуры сбоев. Сначала ознакомьтесь с [CONTRIBUTING.md](../../CONTRIBUTING.md) и [SECURITY.md](../../SECURITY.md).
