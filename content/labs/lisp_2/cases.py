"""Tests for Part 2 of the LISP Interpreter. Run them all with: pytest test.py"""
import json
import os
import tempfile

from labs import Failed, expect, run_program, short, test
from scheme_utils import SchemeNameError, SchemeSyntaxError
from sessions import describe, no_eval, play

MAP_FILTER_REDUCE = os.path.join("test_files", "map_filter_reduce.scm")


def with_functions(lab):
    """Return an initial frame that has the student's map, filter and reduce."""
    no_eval(lab)
    frame = lab.make_initial_frame()
    lab.evaluate_file(MAP_FILTER_REDUCE, frame)
    return frame


def file_result(lab, name, want, frame=None):
    """Check the result of evaluating a file, written as text."""
    no_eval(lab)
    path = os.path.join("test_files", name)
    got = lab.evaluate_file(path) if frame is None else lab.evaluate_file(path, frame)
    got = describe(lab, got)
    if got != want:
        raise Failed(f"evaluate_file({path!r})\nThe result is {got}\nbut it should be {want}")


# ----- Part 1 -----
# Everything from Part 1 should still work.


@test("Part 1", "tokenize and parse")
def _(lab):
    no_eval(lab)
    for source, tokens, tree in [
        ("total", ["total"], "total"),
        (" -41.5 ; a comment", ["-41.5"], -41.5),
        ("(a(b 2)\n c)", ["(", "a", "(", "b", "2", ")", "c", ")"], ["a", ["b", 2], "c"]),
        ("(+ 1;2 3)\n4 ;; 5 ; 6\n;\n7);", ["(", "+", "1", "4", "7", ")"], ["+", 1, 4, 7]),
        ("((lambda () 5))", ["(", "(", "lambda", "(", ")", "5", ")", ")"], [["lambda", [], 5]]),
    ]:
        expect(lab.tokenize(source), tokens, f"tokenize({source!r})")
        expect(lab.parse(tokens), tree, f"parse({tokens!r})")


@test("Part 1", "calculator")
def _(lab):
    no_eval(lab)
    for tree, want in [
        (12, 12),
        (["+", 6, 3, -20, 5], -6),
        (["-", 30, 6, 3, 1], 20),
        (["*", 2, ["+", 3, ["*", 4, ["-", 5, ["+", 6, 7, -9]]]], 10], 140),
        (["/", 60, 2, 3, 5], 2.0),
    ]:
        expect(lab.evaluate(tree), want, f"evaluate({tree!r})")


@test("Part 1", "variables")
def _(lab):
    for name in "variables_1", "variables_2", "unknown_names", "rename_builtin":
        play(lab, name)


@test("Part 1", "functions")
def _(lab):
    for name in (
        "one_function", "function_without_name", "closures", "short_definition",
        "functions_together", "wrong_calls", "functions_as_arguments", "another_name",
        "strange_names", "nested_defines", "function_evaluation",
    ):
        play(lab, name)


@test("Part 1", "scoping")
def _(lab):
    for name in (
        "scoping_1", "scoping_2", "scoping_3", "scoping_4", "scoping_5",
        "deep_scoping_1", "deep_scoping_2", "deep_scoping_3", "deep_scoping_4",
    ):
        play(lab, name)


@test("Part 1", "each initial frame is new")
def _(lab):
    # These programs run at the same time. They take turns, line by line.
    play(
        lab, "variables_1", "closures", "rename_builtin", "scoping_1",
        "scoping_4", "scoping_5", "strange_names", "nested_defines",
    )


# ----- Syntax errors -----


@test("Syntax errors", "lists of tokens")
def _(lab):
    no_eval(lab)
    for text in [
        "( + 1 2 ) )",
        "( + 1 2 ) 3 4",
        "( ( wide open )",
        "closed )",
        ") ( upside down ) (",
        "define a 4",
        "(",
        ")",
        "( a ( b ) ( c )",
    ]:
        tokens = text.split()
        try:
            got = lab.parse(tokens)
        except SchemeSyntaxError:
            continue
        raise Failed(f"parse({tokens})\nreturned {short(got)}\nbut it should raise a SchemeSyntaxError")


@test("Syntax errors", "whole programs")
def _(lab):
    no_eval(lab)
    for source, want in [
        ("total", "total"),
        ("6.5", 6.5),
        ("(blue)", ["blue"]),
        ("(a (b (c d) () ) 5 -5.5)", ["a", ["b", ["c", "d"], []], 5, -5.5]),
        ("(one\n  (two))  ; and ) a comment (", ["one", ["two"]]),
        ("(one two))", SchemeSyntaxError),
        ("((one two)", SchemeSyntaxError),
        (")one two(", SchemeSyntaxError),
        ("(one two ; three)", SchemeSyntaxError),
        ("(one) (two)", SchemeSyntaxError),
        ("one two", SchemeSyntaxError),
        ("(odd#@! names?)", ["odd#@!", "names?"]),
    ]:
        call = f"parse(tokenize({source!r}))"
        try:
            got = lab.parse(lab.tokenize(source))
        except SchemeSyntaxError as error:
            if want is not SchemeSyntaxError:
                raise Failed(f"{call}\nraised a SchemeSyntaxError, but nothing is wrong with this program") from error
            continue
        if want is SchemeSyntaxError:
            raise Failed(f"{call}\nreturned {short(got)}\nbut it should raise a SchemeSyntaxError")
        expect(got, want, call)

    # Two long programs without mistakes.
    with open("expected.json", encoding="utf-8") as file:
        long_programs = json.load(file)
    for name, want in long_programs.items():
        with open(os.path.join("test_files", name + ".scm"), encoding="utf-8") as file:
            tokens = lab.tokenize(file.read())
        expect(tokens, want["tokens"], f"tokenize, for test_files/{name}.scm,")
        expect(lab.parse(tokens), want["tree"], f"parse, for test_files/{name}.scm,")


# ----- Conditions -----


@test("Conditions", "if")
def _(lab):
    play(lab, "conditionals")


@test("Conditions", "comparisons 1")
def _(lab):
    play(lab, "comparisons_1")


@test("Conditions", "comparisons 2")
def _(lab):
    play(lab, "comparisons_2")


@test("Conditions", "and")
def _(lab):
    play(lab, "and")


@test("Conditions", "or")
def _(lab):
    play(lab, "or")


@test("Conditions", "not")
def _(lab):
    play(lab, "not")


@test("Conditions", "short circuits 1")
def _(lab):
    play(lab, "short_circuit_1")


@test("Conditions", "short circuits 2")
def _(lab):
    play(lab, "short_circuit_2")


@test("Conditions", "short circuits 3")
def _(lab):
    play(lab, "short_circuit_3")


@test("Conditions", "short circuits 4")
def _(lab):
    play(lab, "short_circuit_4")


@test("Conditions", "scoping 1")
def _(lab):
    play(lab, "conditional_scoping_1")


@test("Conditions", "scoping 2")
def _(lab):
    play(lab, "conditional_scoping_2")


# ----- Pairs -----


@test("Pairs", "cons")
def _(lab):
    play(lab, "cons")


@test("Pairs", "car and cdr 1")
def _(lab):
    play(lab, "car_cdr_1")


@test("Pairs", "car and cdr 2")
def _(lab):
    play(lab, "car_cdr_2")


# ----- Lists -----


@test("Lists", "making lists")
def _(lab):
    play(lab, "lists")


@test("Lists", "list?")
def _(lab):
    play(lab, "is_list")


@test("Lists", "length")
def _(lab):
    play(lab, "length")


@test("Lists", "list-ref")
def _(lab):
    play(lab, "list_ref")


@test("Lists", "append")
def _(lab):
    play(lab, "append")


@test("Lists", "together")
def _(lab):
    play(lab, "list_operations")


# ----- Files -----


@test("Files", "begin")
def _(lab):
    play(lab, "begin_1")


@test("Files", "evaluate_file 1")
def _(lab):
    file_result(lab, "small_test1.scm", "42")


@test("Files", "evaluate_file 2")
def _(lab):
    file_result(lab, "small_test2.scm", "37")
    frame = lab.make_initial_frame()
    lab.evaluate_file(os.path.join("test_files", "definitions.scm"), frame)
    for expression, want in (["cube", 5], 125), (["fib", 30], 832040):
        expect(lab.evaluate(expression, frame), want, f"After definitions.scm, evaluate({expression}, frame)")


@test("Files", "command-line arguments")
def _(lab):
    def session(arguments, conversation):
        printed = run_program(arguments, "\n".join([line for line, _ in conversation] + ["QUIT", ""]))
        answers = printed.split("in> ")[1:]
        command = " ".join(["python3 lab.py", *arguments])
        if len(answers) < len(conversation):
            raise Failed(f"{command}\ndid not start the REPL. Is run_repl set to True at the end of lab.py?\nIt printed:\n{printed[:1000]}")
        for (line, want), answer in zip(conversation, answers):
            if want not in answer:
                raise Failed(f"{command}\n\nin> {line}\n\nThe answer should contain: {want}\nbut it is:\n{answer[:1000]}")

    session([], [("731", "out> 731"), ("(+ 250 -8)", "out> 242"), ("rent", "EXCEPTION"), ("(double 4)", "EXCEPTION")])
    with tempfile.TemporaryDirectory() as folder:
        names = [os.path.join(folder, name) for name in ("one.scm", "two.scm")]
        for name, text in zip(names, ["(begin (define rent 640)\n (define (double n) (* 2 n)))", "(define total\n (double rent))"]):
            with open(name, "w", encoding="utf-8") as file:
                file.write(text)
        session(names, [("rent", "out> 640"), ("(double 4)", "out> 8"), ("total", "out> 1280"), ("(define rent 1)", "out> 1"), ("total", "out> 1280")])
        session(names[:1], [("(double rent)", "out> 1280"), ("total", "EXCEPTION")])


# ----- Map, filter, reduce -----


@test("Map, filter, reduce", "written in Scheme")
def _(lab):
    no_eval(lab)
    frame = lab.make_initial_frame()
    names = "map", "filter", "reduce"
    for name in names:
        try:
            lab.evaluate(name, frame)
        except SchemeNameError:
            continue
        raise Failed(f"{name} is already in the initial frame.\nDo not write it in lab.py. Write it in Scheme, in {MAP_FILTER_REDUCE}")
    lab.evaluate_file(MAP_FILTER_REDUCE, frame)
    own = lab.evaluate(["lambda", ["n"], "n"], frame)
    for name in names:
        if type(lab.evaluate(name, frame)) is not type(own):
            raise Failed(f"After {MAP_FILTER_REDUCE} was evaluated, {name} should be a function that was written in Scheme.")


@test("Map, filter, reduce", "map 1")
def _(lab):
    play(lab, "map_1", frame=with_functions(lab))


@test("Map, filter, reduce", "map 2")
def _(lab):
    play(lab, "map_2", frame=with_functions(lab))


@test("Map, filter, reduce", "filter 1")
def _(lab):
    play(lab, "filter_1", frame=with_functions(lab))


@test("Map, filter, reduce", "filter 2")
def _(lab):
    play(lab, "filter_2", frame=with_functions(lab))


@test("Map, filter, reduce", "reduce 1")
def _(lab):
    play(lab, "reduce_1", frame=with_functions(lab))


@test("Map, filter, reduce", "reduce 2")
def _(lab):
    play(lab, "reduce_2", frame=with_functions(lab))


@test("Map, filter, reduce", "all three together")
def _(lab):
    play(lab, "map_filter_reduce", frame=with_functions(lab))


@test("Map, filter, reduce", "files 1")
def _(lab):
    file_result(lab, "small_test3.scm", "(101 102 103)", with_functions(lab))


@test("Map, filter, reduce", "files 2")
def _(lab):
    file_result(lab, "small_test4.scm", "(6 -2 0 5.5)", with_functions(lab))


@test("Map, filter, reduce", "files 3")
def _(lab):
    file_result(lab, "small_test5.scm", "((3 2 1 0) 10)", with_functions(lab))


# ----- Changing variables -----


@test("Changing variables", "del")
def _(lab):
    play(lab, "del")


@test("Changing variables", "let 1")
def _(lab):
    play(lab, "let_1")


@test("Changing variables", "let 2")
def _(lab):
    play(lab, "let_2")


@test("Changing variables", "let 3")
def _(lab):
    play(lab, "let_3")


@test("Changing variables", "set!")
def _(lab):
    play(lab, "set")


@test("Changing variables", "with begin")
def _(lab):
    play(lab, "begin_2")


# ----- Programs -----


@test("Programs", "100 frames, 1")
def _(lab):
    play(lab, "deep_nesting_1")


@test("Programs", "100 frames, 2")
def _(lab):
    play(lab, "deep_nesting_2")


@test("Programs", "100 frames, 3")
def _(lab):
    play(lab, "deep_nesting_3")


@test("Programs", "counters")
def _(lab):
    play(lab, "counters")


@test("Programs", "Collatz")
def _(lab):
    play(lab, "collatz")


@test("Programs", "divisors and primes")
def _(lab):
    play(lab, "divisors")


@test("Programs", "bank accounts")
def _(lab):
    play(lab, "bank")


@test("Programs", "mice in many dimensions")
def _(lab):
    play(lab, "mice", frame=with_functions(lab))


@test("Programs", "sudoku")
def _(lab):
    play(lab, "sudoku", frame=with_functions(lab))
