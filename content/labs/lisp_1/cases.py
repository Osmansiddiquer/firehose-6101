"""Tests for Part 1 of the LISP Interpreter. Run them all with: pytest test.py"""
from labs import Failed, expect, short, test
from scheme_utils import SchemeEvaluationError, SchemeNameError
from sessions import no_eval, play


def tokens(lab, source, want):
    """Check the tokens of a program that is given as a string."""
    no_eval(lab)
    expect(lab.tokenize(source), want, f"tokenize({source!r})")


def tree(lab, source, want):
    """Check the result of parse for a list of tokens, given with spaces between them."""
    no_eval(lab)
    got = lab.parse(source.split())
    call = f"parse({short(source.split(), 400)})"
    expect(got, want, call)
    if repr(got) != repr(want):  # 2 and 2.0 are equal, but they are not the same
        raise Failed(f"{call} returned {short(got, 400)}\nbut it should be {short(want, 400)}")


def value(lab, expression, want):
    """Check the value of an expression that is already parsed."""
    no_eval(lab)
    call = f"evaluate({short(expression, 400)})"
    got = lab.evaluate(expression)
    if type(got) is not type(want) or abs(got - want) > 1e-6:
        raise Failed(f"{call} returned {short(got)}\nbut it should be {short(want)}")


def error(lab, expression, kind):
    """Check that evaluating a parsed expression raises an exception."""
    no_eval(lab)
    call = f"evaluate({short(expression, 400)})"
    try:
        got = lab.evaluate(expression)
    except kind:
        return
    except Exception as err:
        raise Failed(f"{call} raised {type(err).__name__}: {err}\nbut it should raise {kind.__name__}") from err
    raise Failed(f"{call} returned {short(got)}\nbut it should raise {kind.__name__}")


# ----- Tokenize -----


@test("Tokenize", "small expressions")
def _(lab):
    tokens(lab, "total", ["total"])
    tokens(lab, "-41.5", ["-41.5"])
    tokens(lab, "(list-price)", ["(", "list-price", ")"])
    tokens(lab, "(+ 12 -3)", ["(", "+", "12", "-3", ")"])
    tokens(lab, "(a(b(c)d)e)", ["(", "a", "(", "b", "(", "c", ")", "d", ")", "e", ")"])
    tokens(lab, "  ( spaces   everywhere )  ", ["(", "spaces", "everywhere", ")"])
    tokens(lab, "()", ["(", ")"])
    tokens(lab, "(ends)) too (early", ["(", "ends", ")", ")", "too", "(", "early"])


@test("Tokenize", "more than one line")
def _(lab):
    want = ["(", "define", "(", "double", "n", ")", "(", "+", "n", "n", ")", ")"]
    tokens(lab, "(define (double n) (+ n n))", want)
    tokens(lab, "(define\n  (double n)\n  (+ n n)\n)", want)
    tokens(lab, "\n\n(define (double\nn)\n\n\n(+\nn\nn))\n", want)


@test("Tokenize", "comments")
def _(lab):
    tokens(lab, "(+ 1 2) ; an easy one", ["(", "+", "1", "2", ")"])
    tokens(lab, "; (not (this line))\n(but this)\n; the end", ["(", "but", "this", ")"])
    tokens(lab, "(+ 1;2 3)\n4 ;; 5 ; 6\n;\n7);", ["(", "+", "1", "4", "7", ")"])


# ----- Parse -----


@test("Parse", "small expressions")
def _(lab):
    tree(lab, "total", "total")
    tree(lab, "64", 64)
    tree(lab, "-0.5", -0.5)
    tree(lab, "3.0", 3.0)
    tree(lab, "--7.5", "--7.5")
    tree(lab, "7.5.1", "7.5.1")
    tree(lab, "( total )", ["total"])
    tree(lab, "( )", [])
    tree(lab, "( + 1 2.5 )", ["+", 1, 2.5])


@test("Parse", "longer expressions")
def _(lab):
    tree(lab, "( define ( cube n ) ( * n n n ) )", ["define", ["cube", "n"], ["*", "n", "n", "n"]])
    tree(lab, "( ( lambda ( ) 5 ) )", [["lambda", [], 5]])
    tree(lab, "( ( ( ( deep ) ) ) and ( not ( so ) ) deep )", [[[["deep"]]], "and", ["not", ["so"]], "deep"])
    tree(lab, "( a ( b 1 ) ( c 2 ( d 3.5 ) ) -4 )", ["a", ["b", 1], ["c", 2, ["d", 3.5]], -4])


# ----- Calculator -----


@test("Calculator", "+ and *")
def _(lab):
    value(lab, 12, 12)
    value(lab, 0.25, 0.25)
    value(lab, ["+", 6, 3], 9)
    value(lab, ["+", 6, 3, -20, 5], -6)
    value(lab, ["*", 6, 3], 18)
    value(lab, ["*", 6, 0.5, 2, -1], -6.0)
    value(lab, ["+", 0.5, 7, 1], 8.5)


@test("Calculator", "- and /")
def _(lab):
    value(lab, ["-", 6, 10], -4)
    value(lab, ["-", 30, 6, 3, 1], 20)
    value(lab, ["-", 5, 0.5], 4.5)
    value(lab, ["/", 9, 2], 4.5)
    value(lab, ["/", 60, 2, 3, 5], 2.0)


@test("Calculator", "expressions in expressions")
def _(lab):
    value(lab, ["+", ["*", 2, 3], ["-", 10, 4]], 12)
    value(lab, ["/", ["+", 7, 8], ["-", 8, 3]], 3.0)
    value(lab, ["*", 2, ["+", 3, ["*", 4, ["-", 5, ["+", 6, 7, -9]]]], 10], 140)
    value(lab, ["-", ["-", ["-", ["-", 100, 1], 2], 3], ["/", ["*", 8, 9], 6, 6]], 92.0)


@test("Calculator", "the functions themselves")
def _(lab):
    no_eval(lab)
    for name, want in ("+", 14), ("-", 10), ("*", 24), ("/", 6.0):
        function = lab.evaluate(name)
        if not callable(function):
            raise Failed(f"evaluate({name!r}) returned {short(function)}\nbut it should be a function")
        got = function(12, 2)
        if got != want:
            raise Failed(f"evaluate({name!r})(12, 2) returned {short(got)}\nbut it should return {short(want)}")


@test("Calculator", "errors")
def _(lab):
    error(lab, [12], SchemeEvaluationError)
    error(lab, [4, 5, 6], SchemeEvaluationError)
    error(lab, [["+", 1, 2], 3], SchemeEvaluationError)
    error(lab, "total", SchemeNameError)
    error(lab, ["modulo", 7, 2], SchemeNameError)
    error(lab, ["+", 1, ["*", 2, "total"]], SchemeNameError)


# ----- Variables -----
# From here on, the programs are in the folder test_inputs.


@test("Variables", "define and look up")
def _(lab):
    play(lab, "variables_1")


@test("Variables", "define has a value")
def _(lab):
    play(lab, "variables_2")


@test("Variables", "unknown names")
def _(lab):
    play(lab, "unknown_names")


@test("Variables", "new names for built-in functions")
def _(lab):
    play(lab, "rename_builtin")


@test("Variables", "every initial frame starts fresh")
def _(lab):
    no_eval(lab)
    first = lab.make_initial_frame()
    for tree in ["define", "total", 5], ["define", "+", "-"]:
        lab.evaluate(tree, first)
    expect(lab.evaluate(["+", "total", 2], first), 3, "After (define total 5) and (define + -), the value of (+ total 2) in the same frame")
    second = lab.make_initial_frame()
    expect(lab.evaluate(["+", 5, 2], second), 7, "After (define + -) in one initial frame, the value of (+ 5 2) in a new one from make_initial_frame()")
    try:
        got = lab.evaluate("total", second)
    except SchemeNameError:
        return
    raise Failed(f"total was defined in one initial frame. In a new one from make_initial_frame(), its value is {short(got)}\nbut it should raise SchemeNameError")


# ----- Functions -----


@test("Functions", "one function")
def _(lab):
    play(lab, "one_function")


@test("Functions", "functions without a name")
def _(lab):
    play(lab, "function_without_name")


@test("Functions", "closures")
def _(lab):
    play(lab, "closures")


@test("Functions", "short definitions")
def _(lab):
    play(lab, "short_definition")


@test("Functions", "functions that call others")
def _(lab):
    play(lab, "functions_together")


@test("Functions", "scoping 1")
def _(lab):
    play(lab, "scoping_1")


@test("Functions", "scoping 2")
def _(lab):
    play(lab, "scoping_2")


@test("Functions", "scoping 3")
def _(lab):
    play(lab, "scoping_3")


@test("Functions", "scoping 4")
def _(lab):
    play(lab, "scoping_4")


@test("Functions", "scoping 5")
def _(lab):
    play(lab, "scoping_5")


@test("Functions", "wrong calls")
def _(lab):
    play(lab, "wrong_calls")


@test("Functions", "functions as arguments")
def _(lab):
    play(lab, "functions_as_arguments")


@test("Functions", "another name for a function")
def _(lab):
    play(lab, "another_name")


@test("Functions", "100 frames, 1")
def _(lab):
    play(lab, "deep_scoping_1")


@test("Functions", "100 frames, 2")
def _(lab):
    play(lab, "deep_scoping_2")


@test("Functions", "100 frames, 3")
def _(lab):
    play(lab, "deep_scoping_3")


@test("Functions", "100 frames, 4")
def _(lab):
    play(lab, "deep_scoping_4")


@test("Functions", "strange names")
def _(lab):
    play(lab, "strange_names")


@test("Functions", "define inside other expressions")
def _(lab):
    play(lab, "nested_defines")


@test("Functions", "function values")
def _(lab):
    play(lab, "function_evaluation")
