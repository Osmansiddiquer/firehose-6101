"""Tests for the Symbolic Algebra lab. Run them all with: pytest test.py"""
import contextlib
import json
import sys

from labs import Failed, expect, short, test

with open("expected.json", encoding="utf-8") as file:
    DATA = json.load(file)

SYMBOLS = {"Add": "+", "Sub": "-", "Mul": "*", "Div": "/"}


def build(lab, text):
    """Make an expression from a string like "Add(Var('x'), Num(2))"."""
    names = {name: getattr(lab, name) for name in ("Var", "Num", *SYMBOLS)}
    return eval(text, names)


def shape(lab, expression):
    """
    Describe an expression with tuples, which can be compared without using
    any code from lab.py. The order of the operands of + and * does not matter.
    """
    if isinstance(expression, lab.BinOp):
        name = type(expression).__name__
        sides = [shape(lab, expression.left), shape(lab, expression.right)]
        return (name, *(sorted(sides, key=repr) if name in ("Add", "Mul") else sides))
    if isinstance(expression, lab.Num):
        return ("Num", float(expression.n))
    if isinstance(expression, lab.Var):
        return ("Var", expression.name)
    raise Failed(f"{short(expression)} should be a symbolic expression.")


def same(lab, got, want, call):
    """Compare an expression with one that is given as a string."""
    if not isinstance(got, lab.Expr):
        raise Failed(f"{call}\nreturned {short(got)}, which is not a symbolic expression.")
    if shape(lab, got) != shape(lab, build(lab, want)):
        raise Failed(f"{call}\nreturned {short(got, 600)}\nbut expected {short(build(lab, want), 600)}")


@contextlib.contextmanager
def no_type_checks(lab, symbols=True, names=True):
    """
    Make type and isinstance fail, except in __init__ and simplify. Also mix up
    the symbols and names that are stored in the classes. That must not make a
    difference, if they are not used to find out the type of an expression.
    """
    def forbid(function):
        def forbidden(*args):
            frame = sys._getframe(1)
            while frame:
                if frame.f_code.co_name in ("__init__", "simplify"):
                    return function(*args)
                frame = frame.f_back
            raise Failed(f"{function.__name__} was called, but not by __init__ or simplify. See the section about type checks.")
        return forbidden

    def banned(name):
        def forbidden(*args):
            raise Failed(f"This lab does not allow {name}.")
        return forbidden

    mixed = []
    order = list(SYMBOLS)
    for name, other in zip(order, order[2:] + order[1::-1]):
        kind = getattr(lab, name)
        for attribute, value in list(vars(kind).items()):
            if symbols and value == SYMBOLS[name]:
                mixed.append((kind, attribute, value, SYMBOLS[other]))
            if names and value == name and attribute != "__qualname__":
                mixed.append((kind, attribute, value, other))
    hidden = {"type": forbid(type), "isinstance": forbid(isinstance), **{name: banned(name) for name in ("eval", "exec", "super")}}
    vars(lab).update(hidden)
    for kind, attribute, _, new in mixed:
        setattr(kind, attribute, new)
    try:
        yield
    finally:
        for kind, attribute, old, _ in mixed:
            setattr(kind, attribute, old)
        for name in hidden:
            delattr(lab, name)


SMALL = [
    ("Add(Num(0), Var('x'))", "0 + x"),
    ("Mul(Var('x'), Num(1))", "x * 1"),
    ("Sub(Var('t'), Num(12))", "t - 12"),
    ("Div(Num(8), Var('k'))", "8 / k"),
    ("Add(Num(31), Num(14))", "31 + 14"),
    ("Sub(Num(3), Num(90))", "3 - 90"),
]
NESTED = [
    ("Add(Num(4), Mul(Var('y'), Num(2)))", "4 + y * 2"),
    ("Add(Div(Var('y'), Num(2)), Num(4))", "y / 2 + 4"),
    ("Mul(Num(4), Add(Var('a'), Var('b')))", "4 * (a + b)"),
    ("Mul(Sub(Var('a'), Var('b')), Num(4))", "(a - b) * 4"),
    ("Div(Add(Var('a'), Var('b')), Var('c'))", "(a + b) / c"),
    ("Div(Var('c'), Sub(Var('a'), Var('b')))", "c / (a - b)"),
    ("Sub(Var('a'), Add(Var('b'), Var('c')))", "a - (b + c)"),
    ("Sub(Var('a'), Sub(Var('b'), Var('c')))", "a - (b - c)"),
    ("Sub(Sub(Var('a'), Var('b')), Var('c'))", "a - b - c"),
    ("Add(Var('a'), Sub(Var('b'), Var('c')))", "a + b - c"),
    ("Add(Var('a'), Add(Var('b'), Var('c')))", "a + b + c"),
    ("Div(Var('a'), Div(Var('b'), Var('c')))", "a / (b / c)"),
    ("Div(Var('a'), Mul(Var('b'), Var('c')))", "a / (b * c)"),
    ("Div(Div(Var('a'), Var('b')), Var('c'))", "a / b / c"),
    ("Mul(Var('a'), Div(Var('b'), Var('c')))", "a * b / c"),
    ("Mul(Var('a'), Mul(Var('b'), Var('c')))", "a * b * c"),
    ("Sub(Var('a'), Mul(Var('b'), Var('c')))", "a - b * c"),
    ("Sub(Mul(Var('a'), Var('b')), Div(Num(1), Var('c')))", "a * b - 1 / c"),
    ("Mul(Add(Num(1), Num(2)), Sub(Num(3), Num(4)))", "(1 + 2) * (3 - 4)"),
    ("Div(Mul(Var('a'), Sub(Num(6), Var('b'))), Num(7))", "a * (6 - b) / 7"),
]


def check_repr(lab):
    for text, _ in SMALL + NESTED + DATA["display"]:
        got = repr(build(lab, text))
        try:
            fine = shape(lab, build(lab, got)) == shape(lab, build(lab, text))
        except (Exception, Failed):
            fine = False
        if not fine:
            raise Failed(f"The repr of an expression should give the same expression again, when Python evaluates it.\nrepr({short(text, 400)[1:-1]})\nis {short(got, 400)}")


def check_str(lab, examples):
    for text, want in examples:
        got = str(build(lab, text))
        if got != want:
            raise Failed(f"str({text})\nis        {short(got, 600)}\nexpected  {short(want, 600)}")


@test("Display", "repr")
def _(lab):
    check_repr(lab)


@test("Display", "repr, without checking types")
def _(lab):
    with no_type_checks(lab, names=False):
        check_repr(lab)


@test("Display", "str of small expressions")
def _(lab):
    check_str(lab, SMALL)


@test("Display", "str with parentheses")
def _(lab):
    check_str(lab, NESTED)


@test("Display", "str of large expressions")
def _(lab):
    check_str(lab, DATA["display"])


@test("Display", "str, without checking types")
def _(lab):
    with no_type_checks(lab, symbols=False):
        check_str(lab, SMALL + NESTED + DATA["display"])


def check_operators(lab):
    x, five = lab.Var("x"), lab.Num(5)
    for call, got, want in (
        ("Var('x') + 2", x + 2, "Add(Var('x'), Num(2))"),
        ("2 + Var('x')", 2 + x, "Add(Num(2), Var('x'))"),
        ("Var('x') - 2.5", x - 2.5, "Sub(Var('x'), Num(2.5))"),
        ("2 - Var('x')", 2 - x, "Sub(Num(2), Var('x'))"),
        ("Var('x') / 2", x / 2, "Div(Var('x'), Num(2))"),
        ("2 / Var('x')", 2 / x, "Div(Num(2), Var('x'))"),
        ("Var('x') * Num(5)", x * five, "Mul(Var('x'), Num(5))"),
        ("3 * Num(5)", 3 * five, "Mul(Num(3), Num(5))"),
        ("Num(5) - 'k'", five - "k", "Sub(Num(5), Var('k'))"),
        ("'k' - Num(5)", "k" - five, "Sub(Var('k'), Num(5))"),
        ("Num(5) / 'k'", five / "k", "Div(Num(5), Var('k'))"),
        ("'k' / Num(5)", "k" / five, "Div(Var('k'), Num(5))"),
        ("'k' + Num(5)", "k" + five, "Add(Var('k'), Num(5))"),
        ("'k' * Num(5)", "k" * five, "Mul(Var('k'), Num(5))"),
        ("(Num(5) + 'k') * 'm'", (five + "k") * "m", "Mul(Add(Num(5), Var('k')), Var('m'))"),
        ("7 + Num(5) * (1 - Var('x'))", 7 + five * (1 - x), "Add(Num(7), Mul(Num(5), Sub(Num(1), Var('x'))))"),
        ("'k' / (Num(5) - 5)", "k" / (five - 5), "Div(Var('k'), Sub(Num(5), Num(5)))"),
    ):
        same(lab, got, want, call)


@test("Operators", "expressions with + - * /")
def _(lab):
    check_operators(lab)


@test("Operators", "the same, without checking types")
def _(lab):
    with no_type_checks(lab):
        check_operators(lab)


def check_evaluate(lab, examples):
    for text, mapping, want in examples:
        expression = build(lab, text)
        got = expression.evaluate(dict(mapping))
        call = f"{short(text, 400)[1:-1]}.evaluate({short(mapping, 300)})"
        if isinstance(got, bool) or not isinstance(got, (int, float)):
            raise Failed(f"{call}\nreturned {short(got)}, but the result should be an int or a float.")
        if abs(got - want) > 1e-4 + 1e-9 * abs(want):
            raise Failed(f"{call}\nreturned {got}, but expected {want}")
        if shape(lab, expression) != shape(lab, build(lab, text)):
            raise Failed(f"{call}\nchanged the expression.")
        for name in list(mapping)[:3]:
            less = {key: value for key, value in mapping.items() if key != name}
            try:
                got = expression.evaluate(less)
            except lab.SymbolicEvaluationError:
                continue
            raise Failed(f"{short(text, 400)[1:-1]}.evaluate({short(less, 300)})\nreturned {short(got)}, but there is no value for {name}. It should raise a SymbolicEvaluationError.")


VALUES = [
    ("Add(Num(0), Var('x'))", {"x": 41}, 41),
    ("Mul(Var('y'), Num(-3))", {"y": 7}, -21),
    ("Div(Mul(Num(5), Var('A')), Num(8))", {"A": 11}, 6.875),
    ("Sub(Var('k'), Add(Var('B'), Var('k')))", {"k": 64, "B": -27}, 27),
    ("Div(Var('p'), Div(Var('q'), Var('r')))", {"q": 6, "p": 9, "r": 4}, 6.0),
    ("Mul(Mul(Var('c'), Var('d')), Var('e'))", {"c": -4, "d": 25, "e": 7, "f": 3}, -700),
]


@test("Evaluate", "small expressions")
def _(lab):
    check_evaluate(lab, VALUES[:5])
    expect(build(lab, VALUES[5][0]).evaluate(VALUES[5][1]), -700, f"{VALUES[5][0]}.evaluate({VALUES[5][1]})")  # f is not in the expression


@test("Evaluate", "large expressions")
def _(lab):
    check_evaluate(lab, DATA["evaluate"])


@test("Evaluate", "the same, without checking types")
def _(lab):
    with no_type_checks(lab):
        check_evaluate(lab, VALUES[:5] + DATA["evaluate"])


DERIVATIVES = [
    ("Num(6)", [["x", "Num(0)"], ["xy", "Num(0)"]]),
    ("Var('x')", [["x", "Num(1)"], ["y", "Num(0)"], ["xx", "Num(0)"]]),
    ("Add(Var('m'), Num(8))", [["m", "Add(Num(1), Num(0))"]]),
    ("Sub(Num(8), Var('m'))", [["m", "Sub(Num(0), Num(1))"]]),
    ("Mul(Var('m'), Num(8))", [["m", "Add(Mul(Var('m'), Num(0)), Mul(Num(8), Num(1)))"]]),
    ("Div(Var('m'), Num(8))", [["m", "Div(Sub(Mul(Num(8), Num(1)), Mul(Var('m'), Num(0))), Mul(Num(8), Num(8)))"]]),
]


def check_derivatives(lab):
    for text, results in DERIVATIVES + DATA["deriv"]:
        expression = build(lab, text)
        for path, want in results:
            got = expression
            for name in path:
                got = got.deriv(name)
            same(lab, got, want, text + "".join(f".deriv({name!r})" for name in path))
        if shape(lab, expression) != shape(lab, build(lab, text)):
            raise Failed(f"{text}.deriv(…) changed the expression.")


@test("Derivatives", "derivatives")
def _(lab):
    check_derivatives(lab)


@test("Derivatives", "the same, without checking types")
def _(lab):
    with no_type_checks(lab):
        check_derivatives(lab)


RULES = [
    ("Add(Num(0), Var('x'))", "Var('x')"),
    ("Add(Var('x'), Num(0))", "Var('x')"),
    ("Sub(Var('x'), Num(0))", "Var('x')"),
    ("Mul(Num(1), Var('x'))", "Var('x')"),
    ("Mul(Var('x'), Num(1))", "Var('x')"),
    ("Div(Var('x'), Num(1))", "Var('x')"),
    ("Mul(Num(0), Var('x'))", "Num(0)"),
    ("Mul(Var('x'), Num(0))", "Num(0)"),
    ("Div(Num(0), Var('x'))", "Num(0)"),
    ("Add(Num(14), Num(9))", "Num(23)"),
    ("Sub(Num(14), Num(90))", "Num(-76)"),
    ("Mul(Num(14), Num(3))", "Num(42)"),
    ("Div(Num(14), Num(4))", "Num(3.5)"),
    ("Num(14)", "Num(14)"),
    ("Var('x')", "Var('x')"),
]
NO_MORE = [
    "Sub(Num(0), Var('x'))", "Div(Num(1), Var('x'))", "Div(Var('x'), Num(0))", "Sub(Var('x'), Var('x'))", "Div(Var('x'), Var('x'))",
    "Add(Var('x'), Var('x'))", "Mul(Var('x'), Var('x'))", "Add(Num(3), Add(Var('x'), Num(2)))",
]
SEVERAL = [
    ("Sub(Mul(Num(1), Var('k')), Num(0))", "Var('k')"),
    ("Div(Var('p'), Sub(Var('q'), Num(0)))", "Div(Var('p'), Var('q'))"),
    ("Add(Mul(Var('p'), Num(1)), Var('b'))", "Add(Var('p'), Var('b'))"),
    ("Mul(Div(Num(0), Var('q')), Var('k'))", "Num(0)"),
    ("Sub(Var('k'), Mul(Num(0), Num(17)))", "Var('k')"),
    ("Mul(Add(Var('p'), Var('q')), Div(Num(8), Num(8)))", "Add(Var('p'), Var('q'))"),
    ("Div(Sub(Num(4), Num(4)), Var('k'))", "Num(0)"),
    ("Add(Num(11), Mul(Num(5), Num(-2)))", "Num(1)"),
    ("Add(Mul(Sub(Num(7), Num(7)), Var('q')), Var('k'))", "Var('k')"),
]


def check_simplify(lab, examples):
    for text, want in examples:
        expression = build(lab, text)
        same(lab, expression.simplify(), want, f"{short(text, 600)[1:-1]}.simplify()")
        if shape(lab, expression) != shape(lab, build(lab, text)):
            raise Failed(f"{short(text, 600)[1:-1]}.simplify() changed the expression.")


@test("Simplify", "one rule")
def _(lab):
    check_simplify(lab, RULES + [(text, text) for text in NO_MORE])


@test("Simplify", "several rules")
def _(lab):
    check_simplify(lab, SEVERAL)


@test("Simplify", "large expressions")
def _(lab):
    check_simplify(lab, DATA["simplify"])


@test("Simplify", "the same, without checking types")
def _(lab):
    with no_type_checks(lab):
        check_simplify(lab, RULES + [(text, text) for text in NO_MORE] + SEVERAL + DATA["simplify"])


def no_eval(lab):
    """Make eval and exec fail in lab.py."""
    def forbidden(*args, **kwargs):
        raise Failed("Do not use eval or exec in this lab.")
    lab.eval = lab.exec = forbidden


@test("Parse", "small expressions")
def _(lab):
    no_eval(lab)
    for text, want in (
        ("t", "Var('t')"), ("35", "Num(35)"), ("7.25", "Num(7.25)"), ("-3.5", "Num(-3.5)"),
        ("(4 + x)", "Add(Num(4), Var('x'))"), ("(-12 * x)", "Mul(Num(-12), Var('x'))"), ("(x - -6)", "Sub(Var('x'), Num(-6))"),
        ("(x - (-.5 / y))", "Sub(Var('x'), Div(Num(-0.5), Var('y')))"), ("((y * 3) + 0)", "Add(Mul(Var('y'), Num(3)), Num(0))"),
        ("((x - y) - z)", "Sub(Sub(Var('x'), Var('y')), Var('z'))"), ("(x - (y - z))", "Sub(Var('x'), Sub(Var('y'), Var('z')))"),
        ("((k - B) / (p * q))", "Div(Sub(Var('k'), Var('B')), Mul(Var('p'), Var('q')))"),
    ):
        same(lab, lab.make_expression(text), want, f"make_expression({text!r})")


@test("Parse", "large expressions")
def _(lab):
    no_eval(lab)
    for text, want in DATA["parse"]:
        same(lab, lab.make_expression(text), want, f"make_expression({short(text, 600)})")
