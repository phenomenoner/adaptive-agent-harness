# Adaptive Agent Harness

**เก็บข้อมูลไว้แล้วถามต่อได้ทันที**

Adaptive Agent Harness (AAR) เป็นสภาพแวดล้อมสำหรับรัน Python แบบโอเพนซอร์สสำหรับ AI เอเจนต์ที่ทำงานกับบริบทยาว เก็บตัวแปรไว้ใน IPython และบันทึกข้อความหรือ JSON เพื่อเปิดดูในเซสชันถัดไปได้

[**เว็บไซต์โครงการ**](https://phenomenoner.github.io/adaptive-agent-harness/th/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · th · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![ค้นหารายการคืนเงินหนึ่งรายการในข้อมูลกว่าล้านตัวอักษร](../assets/long-context.jpg)

## ค้นหารายการคืนเงินหนึ่งรายการในข้อมูลกว่าล้านตัวอักษร

เมื่อกระบวนการเขียนข้อมูลจำลองสิ้นสุดลง อีกกระบวนการหนึ่งจะอ่านเพียง 9 ตัวอักษรจากทั้งหมด 1,200,009 ตัวอักษร ตัวอย่างนี้ไม่ต้องใช้คีย์ API ของโมเดล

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

ในพื้นที่ทำงาน RLM โมเดลหลักจะเขียนโค้ด IPython และใช้ `aar_query` เพื่อถามเกี่ยวกับข้อความที่เลือก รองรับคำถามย่อยหนึ่งระดับ การวางแผน การแก้ไข และคำถามย่อยใช้โควตาการเรียกโมเดลร่วมกัน โฮสต์ต้องอนุญาตเส้นทางเรียกโมเดลแยกต่างหาก

ดูตัวแปรด้วย `aar_vars()` และตรวจสอบรายการที่จะลบด้วย `aar_gc("draft")` ค่าเริ่มต้นต่อโครงการคือข้อมูลที่ไม่ซ้ำกันก่อนบีบอัด 64 MiB และชื่อ 1,024 ชื่อ เฉพาะชื่อที่กำหนด `ttl_seconds` เท่านั้นที่จะหมดอายุ ใช้ `collect()` เพื่อดูรายการล่วงหน้า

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

รัน Python ในสภาพแวดล้อมที่แยกออกมาและเชื่อถือได้ ข้อมูลที่เก็บไว้ไม่ได้เข้ารหัส สำหรับการติดตั้งใหม่ ให้เลือกไดเรกทอรีส่วนตัว ตรวจสอบและรันคำสั่งที่แสดง แล้วรันคำสั่งตั้งค่าซ้ำ

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

รีสตาร์ต Codex Desktop หากใบเสร็จการตั้งค่าระบุ `restart_required: true`. หลังใช้แผนด้วยตนเอง ให้เก็บใบเสร็จ `restart_required_after_manual_apply: true` ไว้. ใบเสร็จ no-op ที่ตามมาซึ่งมี `restart_required: false` ไม่สามารถลบล้างภาระการรีสตาร์ตได้ จากนั้นเรียก `aar_capabilities` ในงานใหม่

> ใช้ $aar-ipython-rlm-long-context นับรายการคืนเงินแยกตามภูมิภาค แล้วเก็บตารางที่กรองแล้วไว้สำหรับคำถามถัดไป

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## จุดที่โดดเด่น

- **การวิจัยเอกสารยาว** — ค้นหา แบ่งส่วน เปรียบเทียบ และสังเคราะห์หลักฐานแบบเวียนซ้ำ
- **การตรวจสอบโค้ดเบส** — รักษาชุดสัญลักษณ์ เส้นทางการเรียก หลักฐานจากการทดสอบ และการเปลี่ยนแปลงที่เป็นตัวเลือกไว้
- **การวิเคราะห์ข้อมูล** — สลับระหว่างคำถามภาษาธรรมชาติกับการดำเนินการบน DataFrame

## การมีส่วนร่วม

ยินดีรับ issues, pull request ที่มุ่งเน้น, รายงานความเข้ากันได้ และ fixture ของความล้มเหลวที่ทำซ้ำได้ โปรดอ่าน [CONTRIBUTING.md](../../CONTRIBUTING.md) และ [SECURITY.md](../../SECURITY.md) ก่อน
