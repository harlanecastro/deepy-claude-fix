"""Ajusta o esquema das ferramentas ao que a API da Anthropic aceita.

A API recusa oneOf, anyOf e allOf no topo do input_schema de uma ferramenta. O WanGP usa oneOf no topo
para dizer "informe path OU paths" (info, move, copy, delete, mkdir, inspect_media). A regra sai do
esquema e vai para a descrição; o próprio WanGP continua validando a chamada ao executar a ferramenta.
"""
import copy
import json

COMBINERS = ("oneOf", "anyOf", "allOf")
WORDS = {"oneOf": "exactly one of", "anyOf": "at least one of", "allOf": "all of"}


def _branch_text(branch) -> str:
    if isinstance(branch, dict) and set(branch) == {"required"} and isinstance(branch["required"], list):
        return " + ".join(str(name) for name in branch["required"])
    return json.dumps(branch, ensure_ascii=False, sort_keys=True)


def rule_text(key: str, branches) -> str:
    items = branches if isinstance(branches, list) else [branches]
    return f"Supply {WORDS[key]}: " + " | ".join(_branch_text(b) for b in items) + "."


def sanitize(schema, description: str = ""):
    """Devolve (esquema sem combinadores no topo, descrição com a regra). Não altera os objetos recebidos."""
    if not isinstance(schema, dict) or not any(key in schema for key in COMBINERS):
        return schema, description
    clean = copy.deepcopy(schema)
    rules = [rule_text(key, clean.pop(key)) for key in COMBINERS if key in clean]
    clean.setdefault("type", "object")
    clean.setdefault("properties", {})
    text = (description or "").rstrip()
    return clean, (text + ("\n" if text else "") + " ".join(rules))
