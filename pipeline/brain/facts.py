"""Computed maths checks: every number a script derives from a formula is recomputed, not trusted.

The writer attaches to a segment
    "math": [{"claim": "doubling the amplitude adds about six decibels", "expr": "20*log10(2)", "value": 6, "unit": "dB"}]
check() evaluates each expr safely (simpleeval when installed, else a small AST evaluator; no names
beyond the maths below), compares with value (2 % or `tol`), and returns errors the writer must fix.
Results go to facts.json next to the script so the scene and the reviewer can reuse the exact numbers.
"""

from __future__ import annotations

import ast
import math
import operator as op

FUNCS = {"sqrt": math.sqrt, "log": math.log, "log10": math.log10, "log2": math.log2, "exp": math.exp,
         "sin": math.sin, "cos": math.cos, "tan": math.tan, "atan": math.atan, "abs": abs, "round": round,
         "min": min, "max": max, "floor": math.floor, "ceil": math.ceil}
NAMES = {"pi": math.pi, "e": math.e, "tau": math.tau, "c_sound": 343.0}   # speed of sound in air at 20 °C, m/s
_OPS = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv, ast.Pow: op.pow,
        ast.Mod: op.mod, ast.FloorDiv: op.floordiv, ast.USub: op.neg, ast.UAdd: op.pos}


def _eval_ast(node):
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
        a, b = _eval_ast(node.left), _eval_ast(node.right)
        if isinstance(node.op, ast.Pow) and abs(b) > 64:
            raise ValueError("exponent too large")
        return _OPS[type(node.op)](a, b)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
        return _OPS[type(node.op)](_eval_ast(node.operand))
    if isinstance(node, ast.Name) and node.id in NAMES:
        return NAMES[node.id]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in FUNCS and not node.keywords:
        return FUNCS[node.func.id](*[_eval_ast(a) for a in node.args])
    raise ValueError(f"not allowed in expr: {ast.dump(node)[:60]}")


def evaluate(expr: str) -> float:
    expr = str(expr).replace("^", "**")
    if len(expr) > 200:
        raise ValueError("expr too long")
    try:
        from simpleeval import simple_eval                     # MIT, maintained; preferred when installed
        return float(simple_eval(expr, functions=FUNCS, names=NAMES))
    except ImportError:
        return float(_eval_ast(ast.parse(expr, mode="eval")))


def check(script: dict) -> tuple[list[str], list[dict]]:
    errors, facts = [], []
    for s in script.get("segments", []):
        for m in s.get("math", []) or []:
            sid, claim = s.get("id"), m.get("claim", "")
            try:
                got = evaluate(m["expr"])
            except Exception as e:                              # noqa: BLE001 - any bad expr is the writer's to fix
                errors.append(f"{sid}: math expr for '{claim}' does not compute ({e}); give a plain formula")
                continue
            want = m.get("value")
            tol = float(m.get("tol", 0.02))
            ok = isinstance(want, (int, float)) and abs(got - want) <= max(tol * abs(got), 0.01)
            facts.append({"segment": sid, "claim": claim, "expr": m["expr"], "value": want, "computed": round(got, 6),
                          "unit": m.get("unit"), "ok": ok})
            if not ok:
                errors.append(f"{sid}: '{claim}' states {want} but {m['expr']} = {got:.4g}"
                              f"{(' ' + m['unit']) if m.get('unit') else ''}; fix the number in the narration and in math.value")
    return errors, facts
