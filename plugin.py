"""Deepy Claude Fix: deixa o motor "Claude Code (external)" do Deepy aceitar as ferramentas do WanGP.

Envolve claude_agent_sdk.tool, o ponto por onde o WanGP registra cada ferramenta para o Claude, e tira
oneOf/anyOf/allOf do topo do esquema (ver schema.py). Não altera nenhum arquivo do WanGP.
"""
import functools

from shared.utils.plugins import WAN2GPPlugin

from .schema import sanitize

PATCHED_FLAG = "_deepy_claude_fix"


def patch_sdk() -> str:
    try:
        import claude_agent_sdk as sdk
    except ImportError:
        return "claude-agent-sdk não instalado; nada a corrigir"
    original = getattr(sdk, "tool", None)
    if original is None:
        return "claude_agent_sdk.tool não encontrado; correção não aplicada"
    if getattr(original, PATCHED_FLAG, False):
        return "já aplicado"

    @functools.wraps(original)
    def tool(name, description, input_schema, *args, **kwargs):
        input_schema, description = sanitize(input_schema, description)
        return original(name, description, input_schema, *args, **kwargs)

    setattr(tool, PATCHED_FLAG, True)
    sdk.tool = tool
    return "aplicado"


class DeepyClaudeFixPlugin(WAN2GPPlugin):
    def __init__(self):
        super().__init__()
        self.name = "Deepy Claude Fix"
        self.description = "Esquemas das ferramentas do WanGP aceitos pelo motor Claude Code do Deepy."
        self.type = ["extension"]
        try:
            print(f"[deepy-claude-fix] {patch_sdk()}")
        except Exception as exc:  # um erro aqui não pode impedir o WanGP de abrir
            print(f"[deepy-claude-fix] correção desativada: {exc}")
