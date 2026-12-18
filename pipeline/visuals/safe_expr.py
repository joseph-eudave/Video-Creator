"""Math expression strings from the writer ("sin(2*pi*x)", "exp(-x^2)") -> a numeric function of x.

The old check only looked at the top-level names of the compiled code, so an expression with a lambda or
an attribute chain inside could reach Python internals. This version walks the whole syntax tree and
accepts only numbers, x, the listed numpy functions and constants, arithmetic, comparisons and
conditional expressions. Anything else is rejected before anything runs.
"""

from __future__ import annotations

import ast

import numpy as np

SAFE_NAMES = {k: getattr(np, k) for k in ("sin", "cos", "tan", "exp", "log", "sqrt", "abs", "pi", "e",
                                          "sinh", "cosh", "tanh", "arctan", "floor", "sign", "maximum", "minimum")}
MAX_LEN = 300
_OPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow, ast.UAdd, ast.USub,
        ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq, ast.And, ast.Or, ast.Not)
_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.IfExp, ast.Call, ast.Name,
          ast.Load, ast.Constant) + _OPS


def check(expr: str) -> ast.Expression:
    src = str(expr).replace("^", "**")
    if len(src) > MAX_LEN:
        raise ValueError(f"expr too long (max {MAX_LEN} characters)")
    tree = ast.parse(src, mode="eval")
    for n in ast.walk(tree):
        if not isinstance(n, _NODES):
            raise ValueError(f"{type(n).__name__} not allowed in expr {expr!r}")
        if isinstance(n, ast.Name) and n.id != "x" and n.id not in SAFE_NAMES:
            raise ValueError(f"name {n.id!r} not allowed in expr {expr!r}")
        if isinstance(n, ast.Call) and (not isinstance(n.func, ast.Name) or n.keywords):
            raise ValueError(f"only plain calls like sin(x) are allowed in expr {expr!r}")
        if isinstance(n, ast.Constant) and not isinstance(n.value, (int, float)):
            raise ValueError(f"only numbers are allowed as constants in expr {expr!r}")
        if isinstance(n, ast.Constant) and abs(n.value) > 1e9:
            raise ValueError(f"number too large in expr {expr!r}")
    return tree


class _Floats(ast.NodeTransformer):
    """Integer constants become floats, so "9^9^9" overflows at once instead of building a huge integer."""

    def visit_Constant(self, n):
        return ast.copy_location(ast.Constant(float(n.value)), n) if isinstance(n.value, int) else n


def f_of(expr: str):
    tree = ast.fix_missing_locations(_Floats().visit(check(expr)))
    code = compile(tree, "<expr>", "eval")
    return lambda x: float(eval(code, {"__builtins__": {}}, {**SAFE_NAMES, "x": x}))  # noqa: S307 - checked above
