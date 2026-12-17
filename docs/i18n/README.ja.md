# Adaptive Agent Harness

**データを残して、次の質問へ。**

Adaptive Agent Harness（AAR）は、長い文脈を扱う AI エージェント向けのオープンソース Python ランタイムです。IPython で変数を保持し、必要なテキストや JSON を別のセッションから参照できます。

[**製品サイト**](https://phenomenoner.github.io/adaptive-agent-harness/ja/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · ja · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![100 万文字を超えるログから返金記録を探す](../assets/long-context.jpg)

## 100 万文字を超えるログから返金記録を探す

合成データを書き込んだプロセスが終了した後、別のプロセスが 1,200,009 文字から 9 文字を取り出します。モデルの API キーは不要です。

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

RLM ワークベンチでは親モデルが IPython コードを書き、選んだ箇所について `aar_query` で一段階の子クエリを実行できます。計画、修正、子クエリで呼び出し回数の上限を共有します。モデル経路はホストで別途承認します。

変数の一覧は `aar_vars()`、解放のプレビューは `aar_gc("draft")` で確認できます。既定の上限はプロジェクトごとに重複を除いた圧縮前のデータ 64 MiB と 1,024 個の名前です。`ttl_seconds` を指定した項目だけが期限切れになります。`collect()` で対象を確認できます。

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

信頼できる隔離環境で Python を実行してください。保存データは暗号化されません。新規インストール用の専用ディレクトリを指定し、表示されたコマンドを確認して適用した後、同じ設定コマンドをもう一度実行します。

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

設定レシートが `restart_required: true` を示した場合は Codex Desktop を再起動してください。手動適用後は `restart_required_after_manual_apply: true` のレシートを保持し、その後の no-op レシートに `restart_required: false` が含まれていても再起動の必要性は取り消されません。続いて新しい task で `aar_capabilities` を呼び出してください。

> $aar-ipython-rlm-long-context で地域別の返金件数を集計し、次の質問のために絞り込んだ表を残してください。

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## 得意な用途

- **長文書の研究**——検索、分割、比較、再帰的な証拠の統合
- **コードベース調査**——symbol sets、call paths、test evidence、candidate changes を保持
- **データ分析**——自然言語の質問と DataFrame 操作を行き来する

## コントリビュート

issues、焦点を絞った pull requests、compatibility reports、再現可能な failure fixtures を歓迎します。まず [CONTRIBUTING.md](../../CONTRIBUTING.md) と [SECURITY.md](../../SECURITY.md) を読んでください。
