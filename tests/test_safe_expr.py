import math

import pytest

import beats
import freeform
import safe_expr

ESCAPES = [
    "(lambda: ().__class__.__bases__[0].__subclasses__())()",
    "().__class__",
    "x.__class__",
    "[c for c in ().__class__.__bases__[0].__subclasses__()]",
    "'a'",
    "sin(x=1)",
    "__import__('os')",
    "(lambda: 1)()",
]


@pytest.mark.parametrize("expr", ["sin(2*pi*x)", "exp(-x^2)", "0.5*sin(x) + 0.25*sin(3*x)", "maximum(x, 0)",
                                  "abs(x) if x > 0 else -x"])
def test_maths_expressions_work(expr):
    assert math.isfinite(safe_expr.f_of(expr)(0.3))


@pytest.mark.parametrize("expr", ESCAPES)
def test_python_tricks_are_rejected(expr):
    with pytest.raises((ValueError, SyntaxError)):
        safe_expr.f_of(expr)


def test_huge_power_overflows_instead_of_hanging():
    f = safe_expr.f_of("9^9^9")
    with pytest.raises(OverflowError):
        f(0.0)


def test_writer_checker_uses_the_same_rules():
    assert beats._expr_ok("sin(x)") is None
    assert beats._expr_ok("(lambda: 1)()")


def test_freeform_curve_strings_are_checked():
    ok = 'result = curve("sin(x)", [0, 6])'
    bad = 'result = curve("(lambda: ().__class__)()", [0, 6])'
    assert not freeform.check(ok)
    assert any("expr" in e for e in freeform.check(bad))
    assert freeform.check('e = "sin(x)"\nresult = curve(e, [0, 6])')   # must be a literal string
