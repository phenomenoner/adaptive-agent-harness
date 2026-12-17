# Adaptive Agent Harness

**احتفظ بالبيانات للسؤال التالي.**

Adaptive Agent Harness ‏(AAR) بيئة تشغيل Python مفتوحة المصدر لوكلاء الذكاء الاصطناعي الذين يعملون على سياقات طويلة. يمكنك إبقاء المتغيرات في IPython وحفظ نصوص أو بيانات JSON للرجوع إليها في جلسة أخرى.

[**موقع المشروع**](https://phenomenoner.github.io/adaptive-agent-harness/ar/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · ar · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![العثور على عملية استرداد واحدة بين أكثر من مليون محرف](../assets/long-context.jpg)

## العثور على عملية استرداد واحدة بين أكثر من مليون محرف

بعد انتهاء العملية التي تكتب البيانات التجريبية، تسترجع عملية أخرى 9 محارف من أصل 1,200,009. يعمل المثال من دون مفتاح للنموذج.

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

في بيئة RLM يكتب النموذج الرئيسي شيفرة IPython ويستخدم `aar_query` لطرح أسئلة حول مقتطفات محددة. تتوفر طبقة واحدة من الاستعلامات الفرعية. تشترك خطوات التخطيط والتصحيح والاستعلامات الفرعية في حد واحد لعدد الاستدعاءات. يتطلب مسار النموذج إذنًا منفصلًا من المضيف.

اعرض المتغيرات عبر `aar_vars()` وعاين ما سيُحرر عبر `aar_gc("draft")`. الحد الافتراضي لكل مشروع هو 64 MiB من البيانات الفريدة قبل الضغط و1,024 اسمًا. تنتهي صلاحية الأسماء التي عُيّن لها `ttl_seconds` فقط. استخدم `collect()` للمعاينة.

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

شغّل Python في بيئة معزولة وموثوقة. تُحفظ البيانات من دون تشفير. للتثبيت الجديد اختر مجلدًا خاصًا وراجع الأوامر المعروضة ونفذها ثم أعد تشغيل أمر الإعداد.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

أعد تشغيل Codex Desktop إذا أشار إيصال الإعداد إلى `restart_required: true`، واحتفظ بإيصال إعادة التشغيل اليدوي `restart_required_after_manual_apply: true` بعد التطبيق. ولا يمكن لإيصال لاحق بلا تغيير يحتوي على `restart_required: false` أن يلغي التزام إعادة التشغيل. ثم استدعِ `aar_capabilities` في مهمة جديدة.

> استخدم $aar-ipython-rlm-long-context لحساب عدد عمليات الاسترداد حسب المنطقة واحتفظ بالجدول بعد التصفية للسؤال التالي.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## أين يتألق

- **البحث في المستندات الطويلة** — البحث عن الأدلة، وتقطيعها، ومقارنتها، وتركيبها تكراريًا
- **استقصاء قواعد الكود** — الاحتفاظ بمجموعات الرموز ومسارات الاستدعاء وأدلة الاختبار والتغييرات المرشحة
- **تحليل البيانات** — الانتقال بين الأسئلة باللغة الطبيعية وعمليات DataFrame

## المساهمة

نرحب بالمشكلات وطلبات السحب المركّزة وتقارير التوافق وتجهيزات الفشل القابلة لإعادة الإنتاج. يُرجى قراءة [CONTRIBUTING.md](../../CONTRIBUTING.md) و[SECURITY.md](../../SECURITY.md) أولًا.
