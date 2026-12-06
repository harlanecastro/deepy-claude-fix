# Deepy Claude Fix (plugin do WanGP)

Com o motor **Claude Code (external)** no Deepy, toda tarefa falha com:

> `tools.N.custom.input_schema: input_schema does not support oneOf, allOf, or anyOf at the top level`

O WanGP usa `oneOf` no topo do esquema de algumas ferramentas (`info`, `move`, `copy`, `delete`, `mkdir`, `inspect_media`) para dizer "informe `path` **ou** `paths`", e a API da Anthropic recusa isso.

## Como funciona
- Envolve `claude_agent_sdk.tool`, por onde o WanGP registra cada ferramenta para o Claude.
- Tira `oneOf`/`anyOf`/`allOf` do topo do esquema e escreve a regra no fim da descrição (ex.: `Supply exactly one of: path | paths.`).
- O WanGP continua validando a chamada quando a ferramenta roda.
- Não altera arquivos do WanGP; sem o `claude-agent-sdk` instalado, não faz nada.

## Instalação
No WanGP: **Apps & PlugIn Manager → Install from URL** → URL deste repositório → reiniciar.

## Conectores da conta
O Claude Code do PC também carrega os conectores MCP da conta claude.ai e os da configuração local. Se um deles tiver `oneOf` no topo de um esquema, a API recusa a chamada inteira. Por isso o plugin faz o Claude Code do Deepy usar **só as ferramentas do WanGP** (`--strict-mcp-config` e `ENABLE_CLAUDEAI_MCP_SERVERS=false`). O Claude Code usado fora do WanGP não muda.

## Diagnóstico
`GET /deepy-claude-fix/status` mostra se a correção está ativa, quantas ferramentas passaram, quais foram ajustadas e as opções enviadas ao Claude Code.
