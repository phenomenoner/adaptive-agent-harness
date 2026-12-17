# Adaptive Agent Harness

**保留数据，接着提问。**

Adaptive Agent Harness（AAR）是面向 AI 智能体的开源 Python 运行时。可以在 IPython 中保留变量，把选定的文本或 JSON 存起来，供新会话查询。

[**产品网站**](https://phenomenoner.github.io/adaptive-agent-harness/zh-CN/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · zh-CN · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![从一百多万个字符中找出一条退款记录](../assets/long-context.jpg)

## 从一百多万个字符中找出一条退款记录

这个示例使用合成数据。写入进程退出后，另一个进程在 1,200,009 个字符中找到并读回 9 个字符。无需模型密钥。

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

在原生 RLM 工作台中，主模型可以编写 IPython 代码，选取证据并通过 `aar_query` 发起一层子查询。规划、修正和子查询共享调用额度。本地 Codex 插件需要由宿主另行授权模型路由。

先用 `aar_vars()` 查看变量。`aar_gc("draft")` 可预览释放操作。每个项目默认可以保存 64 MiB 去重后的未压缩数据和 1,024 个名称。设置 `ttl_seconds` 才会到期，`collect()` 可以预览过期项。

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

请在隔离且可信的环境中执行 Python。数据库未加密。首次安装请使用独立目录，核对并应用工具列出的命令，然后用相同参数重新运行设置。

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

看到 `restart_required: true`，或已经应用了标示 `restart_required_after_manual_apply: true` 的方案，请重启 Codex。之后出现 `restart_required: false` 只说明本次没有新变动，仍需完成上次要求的重启。在新对话中调用 `aar_capabilities`。

> 用 $aar-ipython-rlm-long-context 按地区统计退款笔数，保留筛选后的表格，下一步我还要改条件。

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## 适合哪些任务？

- **长文档分析** — 用 Python 搜索记录，挑出需要判读的段落，再合并判断结果。
- **代码调查** — 保留符号、调用路径和测试结果，方便下一次查询。
- **数据分析** — 在同一张 DataFrame 上换条件，比较不同分组。

## 贡献

欢迎提交问题、修复、兼容性报告和可复现的测试用例。请先阅读 [贡献指南](../../CONTRIBUTING.md) 和 [安全说明](../../SECURITY.md)。
