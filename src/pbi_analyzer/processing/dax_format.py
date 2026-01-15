from __future__ import annotations

import re
from pbi_analyzer.models.schema import ComplexityLevel

_indent = "    "

def format_dax(expression: str) -> str:
    out = []
    indent = 0
    token = ""
    for ch in expression:
        if ch == "(":
            out.append(token.strip())
            out.append("(\n" + _indent * (indent + 1))
            indent += 1
            token = ""
        elif ch == ")":
            if token.strip():
                out.append(token.strip())
            indent = max(indent - 1, 0)
            out.append("\n" + _indent * indent + ")")
            token = ""
        elif ch == ",":
            out.append(token.strip())
            out.append(",\n" + _indent * indent)
            token = ""
        else:
            token += ch
    if token.strip():
        out.append(token.strip())
    return "".join(out).strip()

def complexity_level(expression: str) -> ComplexityLevel:
    expr = expression.lower()
    depth = expression.count("(")
    fns = len(re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*\s*\(", expression))
    length = len(expression)

    if length < 40 and depth <= 1 and fns <= 2:
        return ComplexityLevel.simple
    if length < 200 and depth <= 3 and fns <= 8:
        return ComplexityLevel.medium
    return ComplexityLevel.complex