# Adaptive Agent Harness

**Giữ lại dữ liệu cho câu hỏi tiếp theo.**

Adaptive Agent Harness (AAR) là môi trường chạy Python mã nguồn mở cho tác tử AI xử lý ngữ cảnh dài. Bạn có thể giữ biến trong IPython và lưu văn bản hoặc JSON để tra cứu trong phiên khác.

[**Trang dự án**](https://phenomenoner.github.io/adaptive-agent-harness/vi/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · vi · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Tìm một khoản hoàn tiền trong hơn một triệu ký tự](../assets/long-context.jpg)

## Tìm một khoản hoàn tiền trong hơn một triệu ký tự

Sau khi tiến trình ghi dữ liệu mô phỏng kết thúc, một tiến trình khác đọc lại 9 ký tự trong 1.200.009 ký tự. Ví dụ này không cần khóa API của mô hình.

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

Trong môi trường RLM, mô hình chính viết mã IPython và dùng `aar_query` để hỏi về các đoạn đã chọn. Hệ thống hỗ trợ một cấp truy vấn con. Các bước lập kế hoạch, sửa lỗi và truy vấn con dùng chung hạn mức gọi. Máy chủ phải cấp quyền riêng cho tuyến gọi mô hình.

Dùng `aar_vars()` để liệt kê biến và `aar_gc("draft")` để xem trước những gì sẽ được giải phóng. Mỗi dự án mặc định có 64 MiB dữ liệu riêng biệt trước khi nén và 1.024 tên. Chỉ những tên có `ttl_seconds` mới hết hạn. Dùng `collect()` để xem trước.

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

Chạy Python trong môi trường cô lập và đáng tin cậy. Dữ liệu không được mã hóa. Khi cài mới, hãy chọn thư mục riêng, kiểm tra và thực hiện các lệnh được đề xuất rồi chạy lại lệnh thiết lập.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Khởi động lại Codex Desktop nếu biên nhận thiết lập cho biết `restart_required: true`. Sau khi áp dụng thủ công, giữ lại biên nhận `restart_required_after_manual_apply: true`. Biên nhận no-op về sau có `restart_required: false` không thể xóa bỏ yêu cầu khởi động lại. Sau đó gọi `aar_capabilities` trong một task mới.

> Dùng $aar-ipython-rlm-long-context để đếm số lần hoàn tiền theo khu vực và giữ bảng đã lọc cho câu hỏi tiếp theo.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Những nơi nó phát huy tác dụng

- **nghiên cứu tài liệu dài** — tìm kiếm, chia lát, so sánh và tổng hợp bằng chứng đệ quy
- **điều tra codebase** — duy trì tập symbol, đường dẫn gọi, bằng chứng kiểm thử và thay đổi ứng viên
- **phân tích dữ liệu** — chuyển giữa câu hỏi bằng ngôn ngữ tự nhiên và các thao tác DataFrame

## Đóng góp

Hoan nghênh issue, pull request tập trung, báo cáo tương thích và fixture lỗi có thể tái hiện. Vui lòng đọc [CONTRIBUTING.md](../../CONTRIBUTING.md) và [SECURITY.md](../../SECURITY.md) trước.
