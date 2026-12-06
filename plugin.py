"""Deepy Claude Fix: deixa o motor "Claude Code (external)" do Deepy aceitar as ferramentas do WanGP.

Envolve claude_agent_sdk.tool, o ponto por onde o WanGP registra cada ferramenta para o Claude, e tira
oneOf/anyOf/allOf do topo do esquema (ver schema.py). Também faz o Claude Code do Deepy carregar só as
ferramentas do WanGP (--strict-mcp-config, sem os conectores da conta). Não altera nenhum arquivo do WanGP.
GET /deepy-claude-fix/status mostra se a correção está ativa e quais ferramentas ela ajustou.
"""
import functools
import time

from shared.utils.plugins import WAN2GPPlugin

from .schema import COMBINERS, sanitize

PATCHED_FLAG = "_deepy_claude_fix"
WEB_PATH = "/deepy-claude-fix"
STATE = {"patch": "não aplicado", "tools_seen": 0, "fixed": [], "last_tool_at": None, "options": None}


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
        had = [key for key in COMBINERS if isinstance(input_schema, dict) and key in input_schema]
        input_schema, description = sanitize(input_schema, description)
        STATE["tools_seen"] += 1
        STATE["last_tool_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        if had and name not in STATE["fixed"]:
            STATE["fixed"].append(name)
        return original(name, description, input_schema, *args, **kwargs)

    setattr(tool, PATCHED_FLAG, True)
    sdk.tool = tool
    _watch_options()
    return "aplicado"


def _watch_options() -> None:
    """Guarda, para o diagnóstico, que servidores MCP e fontes de configuração o Claude Code recebe."""
    try:
        from shared.remote_llm.claude_backend import ClaudeBackend
    except Exception:
        return
    original = ClaudeBackend._options
    if getattr(original, PATCHED_FLAG, False):
        return

    @functools.wraps(original)
    def _options(self, sdk, system_prompt, mcp_servers, allowed_tools, *args, **kwargs):
        options = original(self, sdk, system_prompt, mcp_servers, allowed_tools, *args, **kwargs)
        _only_wangp_tools(options)
        STATE["options"] = {"mcp_servers": sorted(mcp_servers or {}), "allowed_tools": len(allowed_tools or []),
                            "setting_sources": getattr(options, "setting_sources", "?"),
                            "strict_mcp_config": getattr(options, "strict_mcp_config", "?"),
                            "extra_args": getattr(options, "extra_args", "?"),
                            "env": sorted((getattr(options, "env", None) or {}).items())}
        return options

    setattr(_options, PATCHED_FLAG, True)
    ClaudeBackend._options = _options


def _only_wangp_tools(options) -> None:
    """O Claude Code do PC também carrega os conectores MCP da conta (claude.ai) e os da configuração local; um deles
    traz oneOf no topo do esquema e a API recusa a chamada inteira. O Deepy só usa as ferramentas do WanGP."""
    extra = getattr(options, "extra_args", None)
    if isinstance(extra, dict):
        extra.setdefault("strict-mcp-config", None)
    env = getattr(options, "env", None)
    if isinstance(env, dict):
        env.setdefault("ENABLE_CLAUDEAI_MCP_SERVERS", "false")


def create_web_app():
    from fastapi import FastAPI

    app = FastAPI()

    @app.get("/status")
    def status():
        return STATE

    return app


class DeepyClaudeFixPlugin(WAN2GPPlugin):
    def __init__(self):
        super().__init__()
        self.name = "Deepy Claude Fix"
        self.description = "Esquemas das ferramentas do WanGP aceitos pelo motor Claude Code do Deepy."
        self.type = ["extension"]
        try:
            STATE["patch"] = patch_sdk()
        except Exception as exc:  # um erro aqui não pode impedir o WanGP de abrir
            STATE["patch"] = f"correção desativada: {exc}"
        print(f"[deepy-claude-fix] {STATE['patch']}")
        try:
            self.register_web_app(WEB_PATH, create_web_app)
        except Exception as exc:
            print(f"[deepy-claude-fix] diagnóstico indisponível: {exc}")
