"""Tests for the Bacon Number lab. Run them all with: pytest test.py"""
import json
import pickle
from itertools import permutations

from labs import Failed, expect, steps, test
from meter import TooMuchWork


def load(name):
    with open(f"resources/{name}.pickle", "rb") as file:
        return pickle.load(file)


with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)

RAW = {name: load(name) for name in ("tiny", "small", "large")}
CASTS = {}
for name, records in RAW.items():
    CASTS[name] = casts = {}
    for a, b, film in records:
        casts.setdefault(film, set()).update((a, b))
TRANSFORMED = {}
BACON = 4724


def transformed(lab, name):
    """Call the lab's transform_data once for each database."""
    if TRANSFORMED.get("lab") is not lab:
        TRANSFORMED.clear()
        TRANSFORMED["lab"] = lab
    if name not in TRANSFORMED:
        TRANSFORMED[name] = lab.transform_data(RAW[name])
    return TRANSFORMED[name]


def check_path(got, casts, length, call):
    """Check a path that goes between actors, where length counts the actors."""
    if length is None or got is None:
        return expect(got, length and "a path", call)
    if not isinstance(got, list):
        raise Failed(f"{call} returned {got!r}. It should be a list.")
    for a, b in zip(got, got[1:]):
        if not any(a in cast and b in cast for cast in casts.values()):
            raise Failed(f"{call} returned {got}, but {a} and {b} never acted together.")
    if len(got) != length:
        raise Failed(f"{call} returned {got}. That path has {len(got)} actors, but there is one with {length}.")


def check_ends(got, first, last, call):
    if got[0] not in first or got[-1] not in last:
        raise Failed(f"{call} returned {got}, which starts or ends with the wrong actor.")


def quick(func, call, limit=30_000_000):
    """Run func(), and stop it if it does far more work than it needs."""
    result = []
    try:
        steps(lambda: result.append(func()), limit)
    except TooMuchWork:
        raise Failed(f"{call} did more than {limit:,} steps, so it was stopped. It may be stuck in a loop, or repeating a lot of work.") from None
    return result[0]


# Part 1

CHAIN = [(0, 1, 5), (1, 2, 5), (3, 2, 6), (3, 4, 7), (4, 8, 7), (2, 50, 8), (50, 9, 9)]


@test("Part 1", "acted_together in a small made-up database")
def _(lab):
    data = lab.transform_data(CHAIN[:])
    for a, b, want in [(0, 1, True), (0, 2, True), (2, 0, True), (3, 2, True), (3, 8, True), (0, 3, False), (50, 0, False), (9, 50, True)]:
        expect(lab.acted_together(data, a, b), want, f"With the database {CHAIN}, acted_together(data, {a}, {b})")


@test("Part 1", "acted_together in small.pickle")
def _(lab):
    data = transformed(lab, "small")
    for pair, want in ((EXPECTED["yes"], True), (EXPECTED["no"], False)):
        for a, b in (pair, pair[::-1]):
            expect(lab.acted_together(data, a, b), want, f"With small.pickle, acted_together(data, {a}, {b})")


@test("Part 1", "acted_together with films that have many actors")
def _(lab):
    raw = [(n, n + 1, 1) for n in range(100)] + [(n, n + 1, 2) for n in range(100, 200)]
    data = lab.transform_data(raw)
    for a, b, want in [(0, 100, True), (99, 3, True), (100, 200, True), (99, 101, False), (0, 200, False)]:
        expect(lab.acted_together(data, a, b), want, f"With 101 actors in each of two films, acted_together(data, {a}, {b})")


@test("Part 1", "acted_together with actors who are not in the database")
def _(lab):
    data = transformed(lab, "small")
    known = EXPECTED["yes"][0]
    for a, b in [(known, -1), (-1, known), (-1, -2)]:
        expect(lab.acted_together(data, a, b), False, f"With small.pickle, acted_together(data, {a}, {b}), where -1 and -2 are not in the database,")


@test("Part 1", "acted_together many times in large.pickle", speed=True)
def _(lab):
    data = quick(lambda: lab.transform_data(RAW["large"]), "transform_data on large.pickle", 20_000_000)
    pairs = [(a, b) for a, b, _ in RAW["large"][:1500]]
    results = quick(lambda: [lab.acted_together(data, a, b) for a, b in pairs], "Calling acted_together 1,500 times", 3_000_000)
    expect(results, [True] * 1500, "acted_together, for 1,500 pairs of actors who appear in a record together,")


# Part 2


def check_own_test(lab, test_name, func_name, rights, wrong):
    """
    Check a test written by the student. It should pass with at least one of
    the correct functions in rights (there may be several shortest paths), and
    fail, or stop with an error, with each of the functions in wrong(right).
    """
    if not callable(getattr(lab, test_name, None)):
        raise Failed(f"There is no function named {test_name} in lab.py.")
    original = getattr(lab, func_name)

    def passes(func, noticed):
        setattr(lab, func_name, func)
        try:
            getattr(lab, test_name)(lab.transform_data(RAW["tiny"]))
            return True
        except noticed:
            return False
        finally:
            setattr(lab, func_name, original)

    right = next((func for func in rights if passes(func, AssertionError)), None)
    if right is None:
        raise Failed(f"{test_name} fails even when {func_name} is correct. Check the answer that your test expects.")
    for problem, func in wrong(right).items():
        if passes(func, Exception):
            raise Failed(f"{test_name} still passes when {func_name} is wrong. For example, it did not notice a version that {problem}.")


TINY_NUMBERS = {0: {4724}, 1: {310, 64}, 2: {52, 871, 1205}}


def check_own_number_test(lab, number):
    rights = [lambda data, n: set(TINY_NUMBERS.get(n, set()))]
    wrong = lambda right: {
        "always returns an empty set": lambda data, n: set(),
        "returns one actor too many": lambda data, n: right(data, n) | {9001},
    }
    check_own_test(lab, f"test_tiny_bacon_number_0{number}", "actors_with_bacon_number", rights, wrong)


@test("Part 2", "your own test: test_tiny_bacon_number_00")
def _(lab):
    check_own_number_test(lab, 0)


@test("Part 2", "your own test: test_tiny_bacon_number_01")
def _(lab):
    check_own_number_test(lab, 1)


@test("Part 2", "your own test: test_tiny_bacon_number_02")
def _(lab):
    check_own_number_test(lab, 2)


@test("Part 2", "actors_with_bacon_number in tiny.pickle")
def _(lab):
    data = transformed(lab, "tiny")
    for n in (0, 1, 2, 3):
        expect(lab.actors_with_bacon_number(data, n), TINY_NUMBERS.get(n, set()), f"With tiny.pickle, actors_with_bacon_number(data, {n})")


@test("Part 2", "actors_with_bacon_number in small.pickle")
def _(lab):
    check_numbers(lab, "small")


@test("Part 2", "actors_with_bacon_number in large.pickle", speed=True)
def _(lab):
    check_numbers(lab, "large")


def check_numbers(lab, name):
    data = transformed(lab, name)
    for n, want in EXPECTED[name]["numbers"].items():
        call = f"With {name}.pickle, actors_with_bacon_number(data, {n})"
        got = quick(lambda: lab.actors_with_bacon_number(data, int(n)), call)
        if not isinstance(got, set):
            raise Failed(f"{call} returned a {type(got).__name__}. It should be a set.")
        extra, missing = got - set(want), set(want) - got
        if extra or missing:
            raise Failed(f"{call} has {len(extra)} actors that should not be there, and {len(missing)} are missing. For example: {min(extra or missing)}.")


@test("Part 2", "actors_with_bacon_number with very large numbers", speed=True)
def _(lab):
    data = lab.transform_data([(BACON, 1, 0)] + [(n, n + 1, n) for n in range(1, 500)])
    for n, want in [(1, {1}), (300, {300}), (500, {500}), (501, set()), (10**20, set())]:
        call = f"With a chain of 500 films, actors_with_bacon_number(data, {n})"
        expect(quick(lambda: lab.actors_with_bacon_number(data, n), call, 2_000_000), want, call)


# Part 3


def brute(start, is_goal, backward=False):
    """Find a shortest path in tiny.pickle by trying every possible path."""
    people = {actor for cast in CASTS["tiny"].values() for actor in cast}
    for size in range(len(people)):
        for rest in permutations(sorted(people - {start}, reverse=backward), size):
            path = [start, *rest]
            if is_goal(path[-1]) and all(any(a in c and b in c for c in CASTS["tiny"].values()) for a, b in zip(path, path[1:])):
                return path
    return None


def wrong_paths(right):
    return {
        "always returns None": lambda *args: None,
        "repeats the last actor": lambda *args: (path := right(*args)) and [*path, path[-1]],
        "forgets the first actor": lambda *args: (path := right(*args)) and path[1:],
    }


@test("Part 3", "your own test: test_tiny_bacon_path")
def _(lab):
    rights = [lambda data, actor, way=way: brute(BACON, lambda a: a == actor, way) for way in (False, True)]
    check_own_test(lab, "test_tiny_bacon_path", "bacon_path", rights, wrong_paths)


@test("Part 3", "bacon_path in small.pickle")
def _(lab):
    check_bacon_paths(lab, "small")


@test("Part 3", "bacon_path in large.pickle", speed=True)
def _(lab):
    check_bacon_paths(lab, "large")


def check_bacon_paths(lab, name):
    data = transformed(lab, name)
    for actor, distance in [[BACON, 0], *EXPECTED[name]["bacon"]]:
        call = f"With {name}.pickle, bacon_path(data, {actor})"
        got = quick(lambda: lab.bacon_path(data, actor), call)
        check_path(got, CASTS[name], None if distance is None else distance + 1, call)
        if got is not None:
            check_ends(got, {BACON}, {actor}, call)


@test("Part 3", "bacon_path when there is no path")
def _(lab):
    data = transformed(lab, "tiny")
    expect(lab.bacon_path(data, 9001), None, "With tiny.pickle, bacon_path(data, 9001)")
    expect(lab.bacon_path(data, 123), None, "With tiny.pickle, bacon_path(data, 123), where 123 is not in the database,")


@test("Part 3", "bacon_path along a chain of 2,000 films", speed=True)
def _(lab):
    data = lab.transform_data([(BACON, 10000, 0)] + [(n, n + 1, n) for n in range(10000, 12000)])
    call = "With a chain of 2,000 films, bacon_path from one end to the other"
    expect(quick(lambda: lab.bacon_path(data, 11500), call), [BACON, *range(10000, 11501)], call)


# Part 4


@test("Part 4", "your own test: test_tiny_actor_to_actor_path")
def _(lab):
    rights = [lambda data, a, b, way=way: brute(a, lambda actor: actor == b, way) for way in (False, True)]
    check_own_test(lab, "test_tiny_actor_to_actor_path", "actor_to_actor_path", rights, wrong_paths)


@test("Part 4", "actor_to_actor_path in small.pickle")
def _(lab):
    check_actor_paths(lab, "small")


@test("Part 4", "actor_to_actor_path in large.pickle", speed=True)
def _(lab):
    check_actor_paths(lab, "large")


def check_actor_paths(lab, name):
    data = transformed(lab, name)
    for a, b, distance in EXPECTED[name]["pairs"]:
        call = f"With {name}.pickle, actor_to_actor_path(data, {a}, {b})"
        got = quick(lambda: lab.actor_to_actor_path(data, a, b), call)
        check_path(got, CASTS[name], None if distance is None else distance + 1, call)
        if got is not None:
            check_ends(got, {a}, {b}, call)


@test("Part 4", "actor_to_actor_path takes the shorter way around a loop")
def _(lab):
    raw = [(n, (n + 1) % 100, n) for n in range(100)]
    data = lab.transform_data(raw)
    for a, b, want in [(0, 3, [0, 1, 2, 3]), (2, 98, [2, 1, 0, 99, 98]), (7, 7, [7])]:
        expect(lab.actor_to_actor_path(data, a, b), want, f"With 100 actors in a loop, actor_to_actor_path(data, {a}, {b})")


# Part 5


@test("Part 5", "your own test: test_tiny_actor_path")
def _(lab):
    rights = [lambda data, a, goal, way=way: brute(a, goal, way) for way in (False, True)]
    wrong = lambda right: wrong_paths(right) | {"never returns None": lambda data, a, goal: right(data, a, goal) or [a]}
    check_own_test(lab, "test_tiny_actor_path", "actor_path", rights, wrong)


@test("Part 5", "actor_path in tiny.pickle")
def _(lab):
    data = transformed(lab, "tiny")
    for start, words, goal, want in [
        (52, "actor < 100", lambda actor: actor < 100, [52]),
        (4724, "actor > 1000 and actor != 4724", lambda actor: actor > 1000 and actor != 4724, [4724, 64, 1205]),
        (310, "False", lambda actor: False, None),
        (4724, "actor > 9000", lambda actor: actor > 9000, None),
    ]:
        expect(lab.actor_path(data, start, goal), want, f"With tiny.pickle, actor_path(data, {start}, lambda actor: {words})")


@test("Part 5", "actor_path in large.pickle", speed=True)
def _(lab):
    data = transformed(lab, "large")
    for a, b, distance in EXPECTED["large"]["pairs"][:4]:
        for words, goal, length in ((f"actor in {{{b}}}", lambda actor: actor in {b}, distance + 1), ("False", lambda actor: False, None)):
            call = f"With large.pickle, actor_path(data, {a}, lambda actor: {words})"
            got = quick(lambda: lab.actor_path(data, a, goal), call)
            check_path(got, CASTS["large"], length, call)
            if got is not None:
                check_ends(got, {a}, {b}, call)


# Part 6


@test("Part 6", "actors_connecting_films in tiny.pickle")
def _(lab):
    data = transformed(lab, "tiny")
    for first, second, want in [(41, 41, 1), (56, 41, [64]), (17, 38, [310, 871]), (77, 17, None), (17, 5, None), (5, 17, None)]:
        call = f"With tiny.pickle, actors_connecting_films(data, {first}, {second})"
        got = lab.actors_connecting_films(data, first, second)
        if want == 1:  # from a film to itself: any one of its actors will do
            check_path(got, CASTS["tiny"], 1, call)
            check_ends(got, CASTS["tiny"][first], CASTS["tiny"][second], call)
        else:
            expect(got, want, call)


@test("Part 6", "actors_connecting_films in small.pickle")
def _(lab):
    check_films(lab, "small")


@test("Part 6", "actors_connecting_films in large.pickle", speed=True)
def _(lab):
    check_films(lab, "large")


def check_films(lab, name):
    data, casts = transformed(lab, name), CASTS[name]
    for first, second, length in EXPECTED[name]["films"]:
        call = f"With {name}.pickle, actors_connecting_films(data, {first}, {second})"
        got = quick(lambda: lab.actors_connecting_films(data, first, second), call)
        check_path(got, casts, length, call)
        if got is not None:
            check_ends(got, casts[first], casts[second], call)
