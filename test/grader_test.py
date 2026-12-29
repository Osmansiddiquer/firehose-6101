"""Run with: npm run test:grader"""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "content/grader"))
os.chdir(ROOT / "content/media/graph_search")  # word_ladder opens words.txt
from readings import CHECKS, grade  # noqa: E402

ANSWERS = json.loads((ROOT / "content/answers.json").read_text())
R2 = "recursion2/"

# (exercise, submission, text expected in the feedback)
REJECTED = [
    # correct but wasteful
    (R2 + "tree_depth", "def tree_depth(t):\n    if not children(t): return 1\n    best = 0\n    for c in children(t):\n        if tree_depth(c) > best: best = tree_depth(c)\n    return best + 1", "too slow"),
    (R2 + "tree_values", "def tree_values(t):\n    out = {value(t)}\n    for c in children(t): out = out | tree_values(c)\n    return out", "too slow"),
    (R2 + "tree_values", "def tree_values(t):\n    out = []\n    todo = [t]\n    while todo:\n        n = todo.pop()\n        if value(n) not in out: out.append(value(n))\n        todo.extend(children(n))\n    return set(out)", "too slow"),
    (R2 + "tree_sum", "def tree_sum(t):\n    if not t: return 0\n    if len(t) == 1: return t[0]\n    return tree_sum(t[1]) + tree_sum([t[0]] + t[2:])", "too slow"),
    (R2 + "gen_code", "def negate_elements(x):\n    x = list(x)\n    for v in x: yield -v", "one at a time"),
    ("graph_search/word_ladder", "ALL_WORDS = {w.strip() for w in open('words.txt')}\nstart_state='patties'\ndef word_ladder_neighbors(s):\n    return [w for w in ALL_WORDS if len(w)==len(s) and sum(a!=b for a,b in zip(w,s))==1]\ndef goal_test_function(s): return s=='foaming'", "too slow"),
    ("flood_fill/ff_helpers", ANSWERS["flood_fill/ff_helpers"]["solution"].replace('return image["pixels"][', 'return list(image["pixels"])['), "too slow"),
    # wrong
    (R2 + "tree_sum", "def tree_sum(t):\n    return value(t)", "expected"),
    (R2 + "tree_sum", "def tree_sum(t):\n    while True: pass", "work limit"),
    (R2 + "tree_sum", "def tree_sum(t):\n    return tree_sum(t)", "RecursionError"),
    (R2 + "tree_sum", "def tree_sum(t)\n    return 1", "SyntaxError (line 1)"),
    (R2 + "tree_sum", "def tree_sum(t):\n    x = 1\n    return t.foo", "AttributeError (line 3)"),
    (R2 + "gen_code", "def negate_elements(x):\n    return [-v for v in x]", "generator"),
    (R2 + "q000000", "def tree_values_gen(t):\n    yield value(t)\n    for c in children(t): tree_values_gen(c)", "gave"),
    ("environment_model/q000015", "b=[311]\na=[307,[308],[309,310],[311],[[311]]]", "same list"),
    ("environment_model/q000016", "c=[0,1,[4,5]]\nd=[2,3,c,[4,5]]\nc.append(d)", "separate copies"),
    ("functions/q000008", "def double(x):\n    return 2*x\nmyfunc = double", "same object"),
    ("flood_fill/listcomp2", "[9, 1, 0, 9]", "With y"),
    ("flood_fill/listcomp1", "[-v for v in x", "not a valid"),
    ("classes/example_linkedlist", "LinkedList(9, LinkedList(7, 8))", "LinkedList"),
    ("graph_search/code_integer_graph", "test_graph = {13:[77,43,0],77:[-32,28],0:[108],-32:[215],28:[42],42:[215],215:[42]}", "From 215"),
    ("flood_fill/ff_helpers", ANSWERS["flood_fill/ff_helpers"]["solution"].replace("image[\"width\"] + col", "image[\"height\"] + col"), "gave"),
    ("backtracking/sudoku_helpers", ANSWERS["backtracking/sudoku_helpers"]["solution"].replace("sc * 3", "sc"), "subgrid"),
]
ACCEPTED = [
    (R2 + "tree_sum", "def tree_sum(t):\n    total, todo = 0, [t]\n    while todo:\n        n = todo.pop()\n        total += value(n)\n        todo += children(n)\n    return total"),
    (R2 + "tree_depth", "def tree_depth(t):\n    kids = children(t)\n    if not kids:\n        return 1\n    return 1 + max([tree_depth(k) for k in kids])"),
    (R2 + "tree_values", "def tree_values(t):\n    out = {value(t)}\n    for c in children(t): out |= tree_values(c)\n    return out"),
    (R2 + "q000000", "def tree_values_gen(t):\n    todo=[t]\n    while todo:\n        n=todo.pop()\n        yield value(n)\n        todo.extend(children(n))"),
    (R2 + "gen_code", "def negate_elements(x):\n    yield from (-v for v in x)"),
    ("recursion/subsequences_returned_by_first_recursive_call", "{(2, 3), (3,), (), (2,)}"),
    ("flood_fill/listcomp1", "[abs(v) for v in x if v < 0]"),
]


class Grader(unittest.TestCase):
    def test_reference_solutions_pass(self):
        coded = {k for k, a in ANSWERS.items() if a["type"] in ("code", "expr")}
        self.assertEqual(coded, set(CHECKS))
        for key in sorted(coded):
            with self.subTest(key):
                result = grade(key, ANSWERS[key]["solution"])
                self.assertTrue(result["ok"], result["message"])

    def test_other_good_answers_pass(self):
        for key, source in ACCEPTED:
            with self.subTest(source):
                result = grade(key, source)
                self.assertTrue(result["ok"], result["message"])

    def test_bad_answers_are_explained(self):
        for key, source, text in REJECTED:
            with self.subTest(source):
                result = grade(key, source)
                self.assertFalse(result["ok"])
                self.assertIn(text, result["message"])

    def test_computed_answers(self):
        """Recompute the answers that a short program can settle."""
        def answer(key):
            return ANSWERS[key]["answers"][0]

        calls = []

        def sum_nested(x):
            calls.append(x)
            if not x:
                return 0
            first = sum_nested(x[0]) if isinstance(x[0], list) else x[0]
            return first + sum_nested(x[1:])

        sum_nested([[[7, 2]]])
        self.assertEqual(answer("recursion/q000001"), str(len(calls)))
        calls.clear()
        sum_nested([[1, 2], [3, [4, 5]], [[[[[6]]]]]])
        self.assertEqual(answer("recursion/q000002"), str(calls.count([])))

        def fib(n):
            calls.append(n)
            return n if n < 2 else fib(n - 1) + fib(n - 2)

        calls.clear()
        fib(16)
        self.assertEqual(answer("functional_programming/fib_num_94"), str(calls.count(10)))


if __name__ == "__main__":
    unittest.main()
