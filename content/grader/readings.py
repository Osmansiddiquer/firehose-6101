"""Checks for the reading exercises where students write code."""
import io
import json
import math
import random
import sys
import traceback
from contextlib import redirect_stdout

from meter import Meter, TooMuchWork, compile_metered, measure

CHECKS = {}
SETUP = {}
EXPRESSIONS = set()  # exercises answered with one expression, bound to `answer`
WORK_LIMIT = 3_000_000


class Wrong(Exception):
    """A failed check, with a message for the student."""


def check(key, setup="", expression=False):
    def register(func):
        if expression:
            EXPRESSIONS.add(key)
        CHECKS[key] = func
        SETUP[key] = setup
        return func
    return register


def expect(condition, message):
    if not condition:
        raise Wrong(message)


def same(got, want, what):
    expect(got == want and type(got) is type(want), f"{what} gave {short(got)}, but expected {short(want)}.")


def short(obj):
    text = repr(obj)
    return text if len(text) < 160 else text[:157] + "..."


def get(ns, name):
    expect(name in ns, f"Define {name}.")
    return ns[name]


def growth(ns, make_run, sizes, allowed, what, limit=WORK_LIMIT):
    """Fail if work grows faster than size ** allowed as the input grows."""
    costs = []
    for n in sizes:
        run = make_run(n)
        try:
            costs.append(measure(ns["__meter__"], run, limit)[1])
        except TooMuchWork:
            raise Wrong(
                f"Correct, but too slow: {what} of size {n} takes over {limit:,} steps. "
                "Look for work that is repeated."
            ) from None
    power = math.log(max(costs[-1], 1) / max(costs[-2], 1)) / math.log(sizes[-1] / sizes[-2])
    ratio = costs[-1] / max(costs[-2], 1)
    expect(
        power <= allowed,
        f"Correct, but too slow: going from {what} of size {sizes[-2]} to size {sizes[-1]} "
        f"multiplied the work by {ratio:.1f}. A better approach grows about as fast as the input.",
    )


# --- environment diagrams

@check("environment_model/q000015")
def _(ns):
    a, b = get(ns, "a"), get(ns, "b")
    expect(a == [307, [308], [309, 310], [311], [[311]]], "The values in a do not match the diagram.")
    expect(b == [311], "The value of b does not match the diagram.")
    expect(a[3] is b, "The fourth slot of a should refer to the same list as b, not an equal copy.")
    expect(a[4][0] is b, "The list in the last slot of a should contain the same list as b.")


@check("environment_model/q000016")
def _(ns):
    c, d = get(ns, "c"), get(ns, "d")
    expect(isinstance(c, list) and isinstance(d, list) and len(c) == len(d) == 4, "c and d should be lists of length 4.")
    expect(c[:2] == [0, 1] and d[:2] == [2, 3], "Check the first two elements of c and d.")
    expect(c[3] is d, "The last slot of c should refer to d.")
    expect(d[2] is c, "The third slot of d should refer to c.")
    expect(c[2] == [4, 5], "The third slot of c should be the list [4, 5].")
    expect(c[2] is d[3], "c and d should share one [4, 5] list, not hold separate copies.")


@check("functions/q000008")
def _(ns):
    double, myfunc = get(ns, "double"), get(ns, "myfunc")
    expect(callable(double) and callable(myfunc), "double and myfunc should both be functions.")
    expect(double is not myfunc, "double and myfunc are the same object. Diagram C has two.")
    for f in (double, myfunc):
        same(f(21), 42, f"{f.__name__}(21)")


# --- list comprehensions and expressions

@check("flood_fill/listcomp2", "y = [3, -1, 0, 3]", expression=True)
def _(ns):
    same(ns["answer"], [9, 1, 0, 9], "With y = [3, -1, 0, 3], your expression")
    for y in ([], [2.5], list(range(8))):
        same(ns["evaluate"](y=y), [v * v for v in y], f"With y = {y}, your expression")


@check("flood_fill/listcomp1", "x = [1, -2, 0, -3]", expression=True)
def _(ns):
    same(ns["answer"], [2, 3], "With x = [1, -2, 0, -3], your expression")
    for x in ([], [5], [-1, -1, 4]):
        same(ns["evaluate"](x=x), [-v for v in x if v < 0], f"With x = {x}, your expression")


@check("classes/example_linkedlist", """
class LinkedList:
    def __init__(self, element, next_node=None):
        self.element = element
        self.next_node = next_node
""", expression=True)
def _(ns):
    node, found = ns["answer"], []
    while node is not None and len(found) < 10:
        expect(isinstance(node, ns["LinkedList"]), f"Each node should be a LinkedList, but one is {short(node)}.")
        found.append(node.element)
        node = node.next_node
    same(found, [9, 7, 8], "Following your nodes")


@check("recursion/subsequences_returned_by_first_recursive_call", expression=True)
def _(ns):
    same(ns["answer"], {(), (2,), (3,), (2, 3)}, "Your expression")


# --- images and boards

@check("flood_fill/ff_helpers")
def _(ns):
    width, height, read, write = (get(ns, n) for n in ("get_width", "get_height", "get_pixel", "set_pixel"))

    def picture(h, w):
        return {"height": h, "width": w, "pixels": [(r, c, 7) for r in range(h) for c in range(w)]}

    image = picture(3, 5)
    same(width(image), 5, "For a picture with 3 rows and 5 columns, get_width")
    same(height(image), 3, "For a picture with 3 rows and 5 columns, get_height")
    for r in range(3):
        for c in range(5):
            same(read(image, r, c), (r, c, 7), f"get_pixel(image, {r}, {c})")
    expect(image == picture(3, 5), "get_pixel changed the picture.")
    write(image, 2, 1, (9, 9, 9))
    want = picture(3, 5)
    want["pixels"][11] = (9, 9, 9)
    expect(image == want, "set_pixel(image, 2, 1, ...) should change that one pixel and nothing else.")
    for name, args in (("get_pixel", ()), ("set_pixel", ((0, 0, 0),))):
        growth(ns, lambda n: lambda p=picture(n, n): ns[name](p, n - 1, n - 1, *args), (20, 80), 0.3, "a picture")


BOARD = [
    [5, 1, 7, 6, 0, 0, 0, 3, 4], [2, 8, 9, 0, 0, 4, 0, 0, 0], [3, 4, 6, 2, 0, 5, 0, 9, 0],
    [6, 0, 2, 0, 0, 0, 0, 1, 0], [0, 3, 8, 0, 0, 6, 0, 4, 7], [0, 0, 0, 0, 0, 0, 0, 0, 0],
    [0, 9, 0, 0, 0, 0, 0, 7, 8], [7, 0, 3, 4, 0, 0, 5, 6, 0], [0, 0, 0, 0, 0, 0, 0, 0, 0],
]


@check("backtracking/sudoku_helpers")
def _(ns):
    def compare(name, args, want):
        got = get(ns, name)([row[:] for row in BOARD], *args)
        expect(got is not None, f"{name} returned None.")
        expect(set(got) == want, f"{name}(board, {', '.join(map(str, args))}) gave {short(got)}, but expected the numbers {sorted(want)}.")

    for i in range(9):
        compare("values_in_row", (i,), set(BOARD[i]) - {0})
        compare("values_in_column", (i,), {row[i] for row in BOARD} - {0})
        r, c = divmod(i, 3)
        compare("values_in_subgrid", (r, c), {v for row in BOARD[3 * r:3 * r + 3] for v in row[3 * c:3 * c + 3]} - {0})


# --- trees and generators

TREES = """
def value(tree):
    return tree[0]

def children(tree):
    return tree[1:]
"""
SAMPLES = [[3], [2, [5]], [9, [2], [3, [99], [16, [7]], [42]]], [-4, [-9], [-2, [-2]]], [1, [1, [1]], [1]]]


def flat(tree):
    return [tree[0]] + [v for child in tree[1:] for v in flat(child)]


def depth(tree):
    return 1 + max(map(depth, tree[1:]), default=0)


def wide(n):
    return [0] + [[i] for i in range(1, n)]


def chain(n):
    tree = [n]
    for i in range(n - 1, 0, -1):
        tree = [i, tree]
    return tree


def bushy(n):
    rng = random.Random(6101)
    nodes = [[i] for i in range(n)]
    for i in range(1, n):
        nodes[rng.randrange(i)].append(nodes[i])
    return nodes[0]


def tree_check(name, reference):
    def run(ns):
        func = get(ns, name)
        for tree in SAMPLES:
            before = repr(tree)
            got = func(tree)
            expect(got is not None, f"{name}({before}) returned None.")
            same(got, reference(tree), f"{name}({before})")
            expect(repr(tree) == before, f"{name} changed the tree it was given.")
        for shape, sizes, power in ((chain, (12, 24), 2.3), (wide, (150, 300), 1.5), (bushy, (400, 800), 1.5)):
            kind = {chain: "a chain-shaped tree", wide: "a wide tree", bushy: "a branching tree"}[shape]
            growth(ns, lambda n: lambda t=shape(n): func(t), sizes, power, kind)
    return run


check("recursion2/tree_sum", TREES)(tree_check("tree_sum", lambda t: sum(flat(t))))
check("recursion2/tree_values", TREES)(tree_check("tree_values", lambda t: set(flat(t))))
check("recursion2/tree_depth", TREES)(tree_check("tree_depth", depth))


def is_generator(obj, name):
    expect(hasattr(obj, "__next__"), f"{name} should be a generator, but it returned {short(obj)}.")


@check("recursion2/gen_code")
def _(ns):
    func = get(ns, "negate_elements")
    is_generator(func([1]), "negate_elements")
    for x in ([1, -2, 0], [], [2.5]):
        same(list(func(x)), [-v for v in x], f"list(negate_elements({x}))")

    seen = []

    def source():
        for i in range(1000):
            seen.append(i)
            yield i

    gen = func(source())
    next(gen)
    expect(len(seen) <= 2, f"To give its first value, your generator read {len(seen)} elements. It should read them one at a time.")
    growth(ns, lambda n: lambda: list(func(list(range(n)))), (400, 800), 1.5, "a list")


@check("recursion2/q000000", TREES)
def _(ns):
    func = get(ns, "tree_values_gen")
    is_generator(func([1]), "tree_values_gen")
    for tree in SAMPLES:
        same(sorted(func(tree)), sorted(flat(tree)), f"Sorting the values from tree_values_gen({tree})")
    for shape in (wide, bushy):
        growth(ns, lambda n: lambda t=shape(n): list(func(t)), (400, 800), 1.5, "a tree")
    growth(ns, lambda n: lambda t=chain(n): list(func(t)), (12, 24), 2.3, "a chain-shaped tree")


# --- graph search

GRAPH = {13: {77, 43, 0}, 77: {-32, 28}, 0: {108}, -32: {215}, 28: {42}, 42: {215}, 215: {-32, 42}, 43: set(), 108: set()}


@check("graph_search/code_integer_graph")
def _(ns):
    graph = get(ns, "test_graph")
    expect(isinstance(graph, dict), "test_graph should be a dictionary.")
    for state in graph:
        expect(state in GRAPH, f"{state!r} is not a state in the picture (states should be ints).")
    for state, want in GRAPH.items():
        got = graph.get(state, [])
        expect(not isinstance(got, int), f"The value for {state} should be a collection of states.")
        expect(set(got) == want, f"From {state}, the arrows lead to {sorted(want) or 'nothing'}, but you have {short(got)}.")


@check("graph_search/word_ladder")
def _(ns):
    words, start = get(ns, "ALL_WORDS"), get(ns, "start_state")
    neighbors, goal = get(ns, "word_ladder_neighbors"), get(ns, "goal_test_function")
    same(start, "patties", "start_state")
    expect(goal("foaming") and not goal("patties") and not goal("foam"), 'goal_test_function should accept "foaming" and nothing else.')

    def adjacent(word):
        found = {word[:i] + c + word[i + 1:] for i in range(len(word)) for c in "abcdefghijklmnopqrstuvwxyz"}
        return (found & words) - {word}

    for word in ("fool", "patties", "a", "foaming", "zebra"):
        got = list(neighbors(word))
        extra, missing = set(got) - adjacent(word), adjacent(word) - set(got)
        expect(not extra, f"Neighbors of {word!r} should not include {sorted(extra)[:3]}.")
        expect(not missing, f"Neighbors of {word!r} should include {sorted(missing)[:3]}.")
    _, cost = measure(ns["__meter__"], lambda: list(neighbors("patties")))
    expect(
        cost < 8000,
        f"Correct, but too slow: finding the neighbors of one word took {cost:,} steps, because it depends on the "
        f"size of the whole word list ({len(words):,} words). Start from the word itself instead.",
    )
    agenda, seen, found = [(start,)], {start}, None
    for path in agenda:
        if goal(path[-1]):
            found = path
            break
        for word in neighbors(path[-1]):
            if word not in seen:
                seen.add(word)
                agenda.append(path + (word,))
    expect(found is not None, "Searching with your functions did not find a path to 'foaming'.")
    print(" -> ".join(found))


# --- running

def explain_error(err):
    if isinstance(err, TooMuchWork):
        return "Stopped: your code passed the work limit. It may be stuck in a loop, or repeating a lot of work."
    if isinstance(err, RecursionError):
        return "RecursionError: a function kept calling itself. Check that every call moves toward a base case."
    lines = [f.lineno for f in traceback.extract_tb(err.__traceback__) if f.filename == "your_code.py"]
    if isinstance(err, SyntaxError) and err.lineno:
        lines = [err.lineno]
    where = f" (line {lines[-1]})" if lines else ""
    message = err.msg if isinstance(err, SyntaxError) else str(err)
    return f"{type(err).__name__}{where}: {message}"


def grade(key, source, only_run=False):
    """Return {"ok", "message", "output"} for one submission."""
    meter, out = Meter(), io.StringIO()
    # Metering adds a frame per call; leave students their usual depth.
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 2500))
    # A fresh name each time, so no state survives between submissions.
    ns = {"__name__": "your_code", "__meter__": meter}
    ok, message = False, ""
    expression = key in EXPRESSIONS
    try:
        with redirect_stdout(out):
            exec(compile_metered(SETUP.get(key, ""), "setup.py"), ns)
            meter.limit = WORK_LIMIT * 10
            if expression:
                source = source.strip()
                program = compile_metered("answer = (\n" + source + "\n)")

                def evaluate(**names):
                    scope = ns | names
                    exec(program, scope)
                    return scope["answer"]

                ns["evaluate"], ns["answer"] = evaluate, evaluate()
            else:
                exec(compile_metered(source), ns)
            if not only_run:
                CHECKS[key](ns)
                ok, message = True, "Correct."
    except Wrong as err:
        message = str(err)
    except (Exception, TooMuchWork, SystemExit, KeyboardInterrupt) as err:
        message = explain_error(err)
        if expression and isinstance(err, SyntaxError):
            message = "That is not a valid Python expression."
    text = out.getvalue()
    if len(text) > 8000:
        text = text[:8000] + "\n... (output cut off)"
    return {"ok": ok, "message": message, "output": text}


if __name__ == "__main__":
    request = json.load(sys.stdin)
    print(json.dumps(grade(request["key"], request["source"])))
