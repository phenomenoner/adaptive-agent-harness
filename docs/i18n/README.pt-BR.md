# Adaptive Agent Harness

**Guarde os dados e faça a próxima pergunta.**

O Adaptive Agent Harness (AAR) é um ambiente de execução Python de código aberto para agentes de IA que lidam com contextos longos. Mantenha variáveis no IPython e salve texto ou JSON para consultar em outra sessão.

[**Site do projeto**](https://phenomenoner.github.io/adaptive-agent-harness/pt-BR/) · [Python 3.11–3.14](../../pyproject.toml) · [MCP v9 · 38](../../schemas/aar-mcp-tools-v9-combined.json) · [MIT](../../LICENSE) · [GitHub Release](https://github.com/phenomenoner/adaptive-agent-harness/releases/tag/v0.7.0a0)

<details>
<summary>🌐 English · 繁體中文 · pt-BR · v0.7.0a0</summary>

**`0.7.0a0` release-contract target** · source text does not establish publication.
See the [release-contract evidence represented by this source](../RELEASE-v0.7.0a0.md).

[English](../../README.md) · [**繁中**](README.zh-TW.md) · [简中](README.zh-CN.md) · [Español](README.es.md) · [Português](README.pt-BR.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md) · [العربية](README.ar.md) · [Italiano](README.it.md) · [Tiếng Việt](README.vi.md) · [ไทย](README.th.md) · [Čeština](README.cs.md) · [Suomi](README.fi.md) · [Norsk](README.no.md) · [Lietuvių](README.lt.md)

</details>

![Um reembolso em mais de um milhão de caracteres](../assets/long-context.jpg)

## Um reembolso em mais de um milhão de caracteres

Depois que o processo que grava os dados sintéticos termina, outro processo recupera 9 caracteres entre 1.200.009. O exemplo dispensa uma chave de modelo.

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

No ambiente RLM, o modelo principal escreve código IPython e usa `aar_query` para consultar trechos selecionados. Há um nível de subconsultas. Planejamento, correções e subconsultas compartilham o limite de chamadas. O sistema hospedeiro autoriza a rota do modelo separadamente.

Liste as variáveis com `aar_vars()` e confira o que seria liberado com `aar_gc("draft")`. Por padrão, cada projeto aceita 64 MiB de dados únicos antes da compressão e 1.024 nomes. Somente nomes com `ttl_seconds` expiram. Use `collect()` para ver a prévia.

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

Execute Python em um ambiente isolado e confiável. Os dados ficam sem criptografia. Para uma nova instalação, escolha um diretório privado, confira e aplique os comandos indicados e repita o comando de configuração.

```sh
# Use only after external GitHub readback confirms the target tag exists.
uv tool install "git+https://github.com/phenomenoner/adaptive-agent-harness.git@v0.7.0a0"
aar-codex-setup --instance-dir /absolute/path/to/private-instance
```

Reinicie o Codex Desktop se o recibo de configuração indicar `restart_required: true`. Após a aplicação manual, preserve o recibo `restart_required_after_manual_apply: true`. Um recibo no-op posterior com `restart_required: false` não elimina a obrigação de reiniciar. Em seguida, chame `aar_capabilities` em uma tarefa nova.

> Use $aar-ipython-rlm-long-context para contar os reembolsos por região e manter a tabela filtrada para a próxima pergunta.

[Codex](../CODEX-INSTALL.md) · [`$aar-operations`](../../skills/aar-operations/SKILL.md) · [`$aar-ipython-rlm-long-context`](../../skills/aar-ipython-rlm-long-context/SKILL.md)

## Onde ele se destaca

- **pesquisa de documentos longos** — buscar, dividir, comparar e sintetizar evidências recursivamente
- **investigação de bases de código** — manter conjuntos de símbolos, caminhos de chamadas, evidências de testes e alterações candidatas
- **análise de dados** — passar de perguntas em linguagem natural para operações com DataFrame

## Contribuição

Issues, pull requests focados, relatos de compatibilidade e fixtures reproduzíveis de falhas são bem-vindos. Leia primeiro [CONTRIBUTING.md](../../CONTRIBUTING.md) e [SECURITY.md](../../SECURITY.md).
