"""Free-form beat (M3 fallback): the writer writes a few lines of Manim when no beat type fits.

    {"type": "manim", "code": "c = Circle(radius=1.5, color=ACC)\\nd = Dot(c.point_at_angle(0.6))\\nresult = VGroup(c, d)"}

The code may only build mobjects: it must assign `result` (a Mobject); the scene fades it in like any
beat. Curves come from expression strings, never Python functions:
    curve("sin(x)", [0, 6.3], ACC)   a graph in scene units;   graph(ax, "sin(x)")   a graph on Axes ax. check() is a strict allow-list over the syntax tree, run by the writer's checker AND again
before running: no imports, no dunder names or attributes, no exec/eval/open/getattr, only names
listed below, at most 40 lines and 2,000 characters. Anything else is rejected, and the scene falls
back to a statement. Loops are allowed but bounded (for over range(n) with n <= 200).
"""

from __future__ import annotations

import ast

MAX_CHARS, MAX_LINES, MAX_RANGE = 2000, 40, 200

MOBJECTS = {"Circle", "Dot", "Line", "Arrow", "DoubleArrow", "DashedLine", "Rectangle", "Square", "RoundedRectangle",
            "Polygon", "RegularPolygon", "Triangle", "Arc", "Annulus", "Ellipse", "Sector", "Brace", "BraceLabel",
            "Text", "MathTex", "Tex", "DecimalNumber", "Integer", "VGroup", "Group", "Axes", "NumberLine",
            "NumberPlane", "ParametricFunction", "FunctionGraph", "CurvedArrow", "Cross", "SurroundingRectangle",
            "BackgroundRectangle", "Underline", "Vector", "Angle", "RightAngle", "Star"}
CONSTS = {"UP", "DOWN", "LEFT", "RIGHT", "UL", "UR", "DL", "DR", "ORIGIN", "PI", "TAU", "DEGREES", "BOLD",
          "ACC", "INK", "MUTED", "BG", "PALETTE", "STAGE_W", "STAGE_H", "WHITE", "BLACK", "GRAY",
          "BLUE", "RED", "GREEN", "YELLOW", "ORANGE", "PURPLE", "TEAL"}
FUNCS = {"range", "len", "min", "max", "abs", "round", "float", "int", "str", "list", "zip", "enumerate",
         "np", "curve", "graph"}
NP_ATTRS = {"sin", "cos", "tan", "exp", "log", "sqrt", "pi", "linspace", "arange", "array", "abs", "clip"}
METHODS = {"move_to", "next_to", "shift", "scale", "rotate", "set_color", "set_fill", "set_stroke", "arrange",
           "arrange_in_grid", "add", "align_to", "to_edge", "set_opacity", "get_center", "get_top", "get_bottom",
           "get_left", "get_right", "point_at_angle", "plot", "c2p", "get_graph_label", "point_from_proportion",
           "scale_to_fit_width", "scale_to_fit_height", "copy", "set_z_index", "get_start", "get_end",
           "get_x_axis_label", "get_y_axis_label", "number_to_point", "n2p", "get_axis_labels", "flip"}
BANNED_NODES = (ast.Import, ast.ImportFrom, ast.Global, ast.Nonlocal, ast.Lambda, ast.FunctionDef, ast.AsyncFunctionDef,
                ast.ClassDef, ast.With, ast.AsyncWith, ast.Try, ast.Raise, ast.While, ast.Await, ast.Yield,
                ast.YieldFrom, ast.Delete, ast.Starred)


def check(code: str) -> list[str]:
    errs = []
    if not isinstance(code, str) or not code.strip():
        return ["manim beat needs code"]
    if len(code) > MAX_CHARS or code.count("\n") + 1 > MAX_LINES:
        return [f"manim code too long (max {MAX_LINES} lines, {MAX_CHARS} characters)"]
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as e:
        return [f"manim code syntax: {e.msg} (line {e.lineno})"]
    assigned = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    for t in ast.walk(tree):
        if isinstance(t, (ast.comprehension,)):
            assigned |= {n.id for n in ast.walk(t.target) if isinstance(n, ast.Name)}
    if "result" not in assigned:
        errs.append("manim code must assign result = <a mobject>")
    allowed = MOBJECTS | CONSTS | FUNCS | assigned
    for n in ast.walk(tree):
        if isinstance(n, BANNED_NODES):
            errs.append(f"manim code: {type(n).__name__} not allowed")
        elif isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in allowed:
            errs.append(f"manim code: name {n.id!r} not allowed")
        elif isinstance(n, ast.Attribute):
            if n.attr.startswith("_"):
                errs.append("manim code: private attributes not allowed")
            elif isinstance(n.value, ast.Name) and n.value.id == "np":
                if n.attr not in NP_ATTRS:
                    errs.append(f"manim code: np.{n.attr} not allowed")
            elif n.attr not in METHODS:
                errs.append(f"manim code: .{n.attr} not allowed")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "range":
            lim = n.args[-1] if n.args else None
            if not (len(n.args) in (1, 2) and isinstance(lim, ast.Constant) and isinstance(lim.value, int)
                    and lim.value <= MAX_RANGE):
                errs.append(f"manim code: range() needs a literal bound <= {MAX_RANGE}")
        elif isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and abs(n.value) > 1e6:
            errs.append("manim code: number too large")
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("curve", "graph"):
            ex = n.args[0 if n.func.id == "curve" else 1] if len(n.args) > (0 if n.func.id == "curve" else 1) else None
            if not (isinstance(ex, ast.Constant) and isinstance(ex.value, str)):
                errs.append(f"manim code: {n.func.id}() needs its expression as a literal string")
            else:
                try:
                    import safe_expr
                    safe_expr.check(ex.value)
                except (SyntaxError, ValueError) as e:
                    errs.append(f"manim code: {e}")
    return list(dict.fromkeys(errs))[:6]


def build(code: str, scope: dict):
    """Run checked code with only the allowed names in scope; returns the result mobject."""
    problems = check(code)
    if problems:
        raise ValueError("; ".join(problems))
    import numpy as np
    names = {k: scope[k] for k in MOBJECTS | CONSTS if k in scope}
    names.update({"range": range, "len": len, "min": min, "max": max, "abs": abs, "round": round, "float": float,
                  "int": int, "str": str, "list": list, "zip": zip, "enumerate": enumerate,
                  "np": type("np", (), {a: getattr(np, a) for a in NP_ATTRS})})
    f_of = scope["f_of"]                                        # the scene's safe expression compiler
    names["curve"] = lambda expr, x_range=(-3, 3), color=None: scope["FunctionGraph"](
        f_of(expr), x_range=list(x_range), color=color or scope["ACC"])
    names["graph"] = lambda axes, expr, color=None: axes.plot(f_of(expr), color=color or scope["ACC"])
    env = {"__builtins__": {}, **names}
    exec(compile(ast.parse(code, mode="exec"), "<manim beat>", "exec"), env)   # noqa: S102 - allow-listed above
    res = env.get("result")
    if not hasattr(res, "get_center"):
        raise ValueError("result is not a mobject")
    return res
