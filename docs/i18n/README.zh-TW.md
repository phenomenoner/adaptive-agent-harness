# Adaptive Agent Harness

**資料留著，下一題接著問。**

Adaptive Agent Harness（AAR）是一套開源 Python 執行環境，讓 AI 代理可以反覆處理超出對話長度的資料。
同一個 IPython 工作區能沿用變數和表格。想跨對話回查，就把需要的文字或 JSON 另存下來。
遇到需要判讀的內容，遞迴語言模型（Recursive Language Model，RLM）可以挑出片段，分次詢問。

[**產品網站**](https://phenomenoner.github.io/adaptive-agent-harness/zh-TW/) · [**試跑範例**](#快速開始) · [**安裝到 Codex**](#在-codex-app-使用) · [**保留與回收**](#資料會留多久) · [**English**](../../README.md)

![從成排的玻璃資料卡中選出一筆紀錄，只取回需要的小片段](../assets/long-context.jpg)

Python 3.11–3.14 · [MCP v9 的 38 個工具](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT 授權](../../LICENSE) · [公開測試版](https://github.com/phenomenoner/adaptive-agent-harness/releases)

<details>
<summary>版本資訊與其他語言</summary>

**`0.7.0a0` release-contract target** · [GitHub](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0) · source text does not establish publication.

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

## 昨天讀完 40 萬筆紀錄，今天只想查一筆退款

假設昨天已經把訂單紀錄存進 AAR，當時執行 Python 的程序也關了。今天只要指定名稱和內容摘要，
就能搜尋退款紀錄，讀回 `refund=42`。這份[可重跑的範例](../../examples/recall.py)會用合成資料
實際啟動兩個程序，過程中不會呼叫語言模型。

```text
Stored 1,200,009 characters. Writer exited.
Recovered 9 characters: refund=42
```

1,200,009 是原始資料的字元數，9 是取回的字元數。搜尋時仍可能掃過全部壓縮區塊。
這個例子用來驗證跨程序讀取，不能據此推算模型費用或回答正確率。

## 快速開始

安裝 [uv](https://docs.astral.sh/uv/) 和 Git 後，先到
[GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)
核對版本與檢查碼，再執行下列指令。

```sh
git clone --branch v0.7.0a0 --depth 1 https://github.com/phenomenoner/adaptive-agent-harness.git
cd adaptive-agent-harness
uv run --locked python examples/recall.py
```

範例結束時會關閉暫存資料庫並移除範例資料。若要日後回查，請在自己的私人目錄中指定專用資料庫，
保存資料名稱和 `put` 傳回的 SHA-256 摘要。下面的範例把暫存期限設為一小時。

```python
from aar.context import ContextStore

store = ContextStore("orders.sqlite3")
ref = store.put("orders-v1", "ok\n" * 400_000 + "refund=42", ttl_seconds=3600)

# 下次以同一個檔案、名稱及摘要核對資料
saved = ContextStore("orders.sqlite3", create=False)
i = saved.find("orders-v1", "refund=", digest=ref)
assert i >= 0
print(saved.slice("orders-v1", i, i + 80, digest=ref))  # refund=42
```

## 在 Codex App 使用

首次安裝可以使用指定版本的原始碼，也可以依照[安裝指南](../CODEX-INSTALL.md)在獨立環境中安裝 wheel。
將指令中的路徑換成你的私人資料夾絕對路徑。若已有舊版，請保留原來的執行環境與資料庫。

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

先看設定工具列出的 Codex 指令，套用後再以相同參數執行一次設定工具。看到 `restart_required: true`，
或已套用標示 `restart_required_after_manual_apply: true` 的設定，就要重新開啟 Codex。
之後若看到 `restart_required: false`，只代表那一次沒有新的變動。請完成前一次要求的重啟，
再開新對話執行 `aar_capabilities`。

在新對話中試試這個問題。

> 用 $aar-ipython-rlm-long-context 幫我分析 orders.csv，統計各地區退款筆數。先把篩選後的表格留在 IPython，只給我看統計結果。

接著問「如果排除 50 元以下的退款，哪個地區的筆數變化最大？」就能沿用同一份表格。
想隔天接續，請明確指定哪些文字或 JSON 需要保存。外掛也附上 `$aar-operations` 操作說明
與 `$aar-ipython-codegraph` 程式碼查詢指南。

## 哪種工作適合交給 AAR？

| 想做的事 | 建議入口 | 可以沿用的資料 |
|---|---|---|
| 改條件、算總額、合併表格 | `aar_program_workspace_execute` | 同一個 IPython 核心中的變數、函式與 DataFrame |
| 關掉工作區以後還要查資料 | `aar_context.for_project(project)` | 已保存的文字或 JSON、名稱、摘要與期限 |
| 逐筆判讀備註後合併結果 | `aar_rlm_workbench_execute` | 這項工作專用的 IPython 狀態、檢查點與模型回執 |
| 問一次，或先找證據再問一次 | `aar_rlm_execute` | 固定流程裡的步驟與回執 |

## RLM 在這裡怎麼運作？

[遞迴語言模型](https://arxiv.org/abs/2512.24601)把長資料留在可由程式操作的環境。
主模型決定下一步要跑什麼 Python 程式。程式挑出需要判讀的片段，用 `aar_query`
交給主機發出子查詢，再由 Python 整理回覆。主模型看到精簡的回饋，就能決定是否繼續。

目前支援一層子查詢。規劃、修正與子查詢共用呼叫額度，主機掌握金鑰、授權、用量與最終交付。
本機 Codex 外掛預設可以執行 IPython，使用中的代理可自行判讀節錄。
要使用有回執的 RLM 工作台，主機還要提供符合授權的[模型路由](../MODEL-ROUTING-AND-EVALUATION.md)。

[流程測試](../../tests/test_workbench_long_context.py)使用 1,020,013 個字元的合成資料，
由兩個 IPython 程式區塊、三次規劃請求和兩次子查詢完成加總，並核對五筆回執。
測試使用預先設定的模型回覆，驗證的是資料流與計數。

## 資料會留多久？

- **工作區變數**留在執行中的 IPython。`aar_vars()` 可查看清單，`aar_gc("draft", outputs=True)`
  可以先預覽要移除的變數和輸出快取。加上 `apply=True` 才會執行。其他參照仍可能占用記憶體。
- **跨對話資料**存在本機 SQLite。同一份內容只存一次。每個專案預設可存 64 MiB 的相異未壓縮內容與 1,024 個名稱。
  沒設期限的資料會保留。成功寫入時，系統會順便收回該資料庫裡已到期且沒有其他名稱引用的內容。
- **操作紀錄、檢查點與交付檔案**由執行環境另外保存。內容回收不會清理這些資料或你的原始檔案。
  工作台只會從完整且可驗證的檢查點自動續算。共用的可變物件、順序有意義的字典與自訂型別，可能需要另外匯出。

若要查看閒置專案可回收的空間，可以執行
`aar-admin context gc --root /absolute/path/to/private-instance/runtime/contexts`。
先看數量與容量，確認整個目錄的回收範圍後，再決定是否加上 `--apply`。
詳見[繁中操作指南](../LONG-CONTEXT.zh-TW.md)。

## 使用範圍與版本證據

IPython 具有該程序的檔案和網路權限。請使用可信任的隔離環境。本機資料庫沒有加密，
傳送片段前請先確認授權。[安全說明](../../SECURITY.md)

[版本契約](../../profiles/release-status-v1.json)記載預期行為。`v0.7.0a0` 的確切原始碼、
套件、CI 與驗證範圍，以 GitHub 的 `adaptive-agent-runtime-v0.7.0a0-release-receipt.json` 為準。
正式環境、PyPI 與官方外掛目錄各自需要另外的證據。

[版本說明](../RELEASE-v0.7.0a0.md) · [主機相容性](../../HOST-COMPATIBILITY.md) · [技術狀態](../../TECHNICAL-STATUS.md) · [參與開發](../../CONTRIBUTING.md)

<details>
<summary>Release metadata</summary>

`v0.7.0a0` release-contract evidence represented by this source is documented in the [release notes](../RELEASE-v0.7.0a0.md).

</details>
