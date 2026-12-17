# Adaptive Agent Harness

**데이터를 남겨 두고 다음 질문을 이어 가세요.**

Adaptive Agent Harness(AAR)는 긴 문맥을 다루는 AI 에이전트용 오픈 소스 Python 런타임입니다. IPython에서 변수를 유지하고 필요한 텍스트나 JSON을 저장해 다른 세션에서 다시 읽을 수 있습니다.

[**제품 웹사이트**](https://phenomenoner.github.io/adaptive-agent-harness/ko/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · ko · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![백만 자가 넘는 로그에서 환불 한 건 찾기](../assets/long-context.jpg)

## 백만 자가 넘는 로그에서 환불 한 건 찾기

합성 데이터를 기록한 프로세스가 종료된 후 다른 프로세스가 1,200,009자에서 9자를 읽습니다. 모델 API 키는 필요하지 않습니다.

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

RLM 워크벤치에서는 상위 모델이 IPython 코드를 작성하고 선택한 구간을 `aar_query` 로 한 단계 더 질의합니다. 계획, 수정, 하위 질의가 호출 한도를 공유합니다. 호스트에서 모델 경로를 별도로 승인해야 합니다.

변수는 `aar_vars()` 로 확인하고 `aar_gc("draft")` 로 해제 대상을 미리 봅니다. 프로젝트마다 기본적으로 중복 제거 후 압축 전 용량 64 MiB와 이름 1,024개까지 저장합니다. `ttl_seconds` 를 설정한 항목만 만료되며 `collect()` 로 미리 확인할 수 있습니다.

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

신뢰할 수 있는 격리 환경에서 Python을 실행하세요. 저장소는 암호화되지 않습니다. 새 전용 디렉터리를 지정하고 제시된 명령을 검토해 적용한 다음 같은 설정 명령을 다시 실행하세요.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

설정 receipt에 `restart_required: true`가 표시되면 Codex Desktop을 다시 시작하세요. 수동 적용 후에는 `restart_required_after_manual_apply: true`인 receipt를 보존해야 하며, 나중의 no-op receipt에 `restart_required: false`가 표시되어도 다시 시작해야 할 의무는 사라지지 않습니다. 그런 다음 새 task에서 `aar_capabilities`를 호출하세요.

> $aar-ipython-rlm-long-context 로 지역별 환불 건수를 구하고 다음 질문에서 쓸 수 있게 필터링한 표를 남겨 주세요.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## 특히 잘 맞는 분야

- **긴 문서 연구**——검색, 조각내기, 비교 및 증거의 재귀적 종합
- **코드베이스 조사**——symbol sets, call paths, test evidence 및 candidate changes 유지
- **데이터 분석**——자연어 질문과 DataFrame 작업 사이를 오가기

## 기여하기

issues, 집중된 pull requests, compatibility reports 및 재현 가능한 failure fixtures를 환영합니다. 먼저 [CONTRIBUTING.md](../../CONTRIBUTING.md)와 [SECURITY.md](../../SECURITY.md)를 읽어 주세요.
