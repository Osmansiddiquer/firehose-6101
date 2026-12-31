"""Tests for the Mice-sleeper lab. Run them all with: pytest test.py"""
import hashlib
import json
import sys

from labs import Failed, expect, short, test

sys.setrecursionlimit(20_000)  # recursive programs may go through a whole board in one move

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)


def shape(flat, dims):
    """Turn a flat list of cells into nested lists."""
    for size in reversed(dims[1:]):
        flat = [flat[i:i + size] for i in range(0, len(flat), size)]
    return flat


def as_board(numbers, dims):
    return shape(["m" if number < 0 else number for number in numbers], dims)


def show(array):
    """Nested lists, with a line for each of the outer ones."""
    if isinstance(array, list) and array and isinstance(array[0], list):
        return "\n".join(f"    {row}" for row in array[:30])
    return f"    {array}"


def same(got, want, what, story=""):
    if got != want:
        raise Failed(f"{what} is wrong.{story}\nYour program has:\n{show(got)}\nIt should be:\n{show(want)}")


class Lab:
    """The functions for boards with two dimensions, or with any number."""

    def __init__(self, lab, flat):
        self.lab, self.flat = lab, flat
        self.name = "2d" if flat else "nd"

    def call(self, name, *args):
        return getattr(self.lab, f"{name}_{self.name}")(*args)

    def new(self, dims, mice):
        return self.call("new_game", *dims, mice) if self.flat else self.call("new_game", tuple(dims), mice)

    def at(self, name, game, place):
        return self.call(name, game, *place) if self.flat else self.call(name, game, tuple(place))

    def code(self, name, place):
        return f"{name}_{self.name}(game, {', '.join(map(str, place)) if self.flat else tuple(place)})"


class Places:
    """Choose where random_coordinates will put the mice."""

    def __init__(self, lab, seed=None, places=None):
        self.lab, self.seed, self.places = lab, seed, places

    def __enter__(self):
        self.original = self.lab.random_coordinates
        if self.places:
            self.lab.random_coordinates = self.repeat
        else:
            self.original.seed = self.seed

    def repeat(self, dimensions):
        for _ in range(1000):
            yield from (tuple(place) for place in self.places)
        raise Failed("Your program is adding a mouse, but there is no place for it that is allowed. Should mice have been added at all by this call?")

    def __exit__(self, *_):
        self.original.seed = None
        self.lab.random_coordinates = self.original


def play(lab, case, flat=False):
    """Play a whole game and check everything after each move. This yields
    after each move, so that several games can take turns."""
    kit, dims = Lab(lab, flat), case["dims"]
    size = 1
    for length in dims:
        size *= length
    visible, beds, started = [False] * size, set(), False
    where = Places(lab, case["seed"], case.get("places"))
    code = [f"random_coordinates.seed = {case['seed']}",
            f"game = new_game_{kit.name}({', '.join(map(str, dims)) if flat else tuple(dims)}, {case['mice']})"]
    with where:
        game = kit.new(dims, case["mice"])
    for (kind, place), (result, new, state) in zip(case["moves"], case["steps"]):
        name = "toggle_bed" if kind == "b" else "reveal"
        code.append(kit.code(name, place))
        with where:
            got = kit.at(name, game, place)
        story = "\nThis code shows the problem. Try it at the end of lab.py:\n\n" + "\n".join(code) + "\n"
        if got is not result if kind == "b" else got != result:
            raise Failed(f"The last call returned {got!r}, but it should return {result!r}." + story)
        spot = 0
        for x, length in zip(place, dims):
            spot = spot * length + x
        if kind == "b" and result is not None:
            beds ^= {spot}
        for i in new:
            visible[i] = True
        started = started or bool(new)
        numbers = case["board"] if started else [0] * size
        same(game["board"], as_board(numbers, dims), 'game["board"]', story)
        same(game["visible"], shape(visible, dims), 'game["visible"]', story)
        if game["state"] != state:
            raise Failed(f'game["state"] is {game["state"]!r}, but it should be {state!r}.' + story)
        signs = ["m" if number < 0 else str(number or " ") for number in numbers]
        seen = [sign if shown else "B" if i in beds else "_" for i, (sign, shown) in enumerate(zip(signs, visible))]
        same(kit.call("render", game), shape(seen, dims), f"The result of render_{kit.name}(game)", story)
        same(kit.call("render", game, True), shape(signs, dims), f"The result of render_{kit.name}(game, True)", story)
        yield


def play_all(lab, cases, flat=False):
    for case in cases:
        for _ in play(lab, case, flat):
            pass


def take_turns(lab, cases, flat=False):
    """Play several games, one move at a time in each of them."""
    games = [play(lab, case, flat) for case in cases]
    while games:
        still = []
        for game in games:
            try:
                next(game)
                still.append(game)
            except StopIteration:
                pass
            except Failed as err:
                raise Failed(f"With {len(cases)} games in progress at the same time: {err}") from None
        games = still


def check_new(lab, dims, flat):
    kit, size = Lab(lab, flat), 1
    for length in dims:
        size *= length
    for mice in (0, 1, 10):
        game = kit.new(dims, mice)
        story = f" (dimensions {tuple(dims)}, {mice} mice)"
        want = {"dimensions": tuple(dims), "state": "ongoing", "board": shape([0] * size, dims), "visible": shape([False] * size, dims)}
        for key, value in want.items():
            if key not in game:
                raise Failed(f"A new game has no key {key!r}.")
            same(game[key], value, f"game[{key!r}] of a new game{story}")


def check_placing(lab, cases, flat):
    kit = Lab(lab, flat)
    for case in cases:
        dims, bad = case["dims"], {tuple(place) for place in case["disallowed"]}
        with Places(lab, case["seed"]):
            game = kit.new(dims, case["mice"])
            kit.call("place_mice", game, case["mice"], bad)
        same(game["board"], as_board(case["board"], dims), f"With random_coordinates.seed = {case['seed']}, dimensions {tuple(dims)}, {case['mice']} mice and {len(bad)} disallowed places, the board after place_mice_{kit.name}")


def item(array, place):
    for x in place:
        array = array[x]
    return array


def check_first(lab, case, flat):
    """One mouse on a larger board: is it where it should be after a first move?"""
    kit, dims = Lab(lab, flat), case["dims"]
    for click, mouse, want, state in case["clicks"]:
        game = kit.new(dims, 1)
        count = kit.at("reveal", game, click)
        story = f" on a board with the dimensions {tuple(dims)} and one mouse, when the first move is {kit.code('reveal', click)}"
        if item(game["board"], mouse) != "m":
            raise Failed(f"There should be a mouse at {tuple(mouse)}{story}.")
        if count != want or game["state"] != state:
            raise Failed(f"The result should be {want}, and the state should be {state!r},{story}. But the result is {count}, and the state is {game['state']!r}.")


@test("2D", "new_game_2d")
def _(lab):
    for rows in (1, 10, 21):
        for columns in (7, 16):
            check_new(lab, [rows, columns], True)


@test("2D", "place_mice_2d")
def _(lab):
    check_placing(lab, EXPECTED["place2d"], True)


@test("2D", "the first move is always safe")
def _(lab):
    check_first(lab, EXPECTED["first2d"], True)


@test("2D", "whole games, first half")
def _(lab):
    play_all(lab, EXPECTED["2d"][:4], True)


@test("2D", "whole games, second half")
def _(lab):
    play_all(lab, EXPECTED["2d"][4:], True)


@test("2D", "several games at the same time")
def _(lab):
    take_turns(lab, EXPECTED["2d"][2:6], True)


@test("ND", "new_game_nd")
def _(lab):
    for dims in ([3, 4], [5, 6, 7], [6], [5, 4, 6, 3], [4, 3, 2, 5, 2]):
        check_new(lab, dims, False)


@test("ND", "place_mice_nd")
def _(lab):
    check_placing(lab, EXPECTED["placend"], False)


@test("ND", "the first move is always safe")
def _(lab):
    check_first(lab, EXPECTED["firstnd"], False)


@test("ND", "place_mice_nd on a large board")
def _(lab):
    dims = (6, 5, 6, 5, 6, 5)
    with Places(lab, 483920):
        game = lab.new_game_nd(dims, 4000)
        lab.place_mice_nd(game, 4000, set())
    if hashlib.sha256(repr(game["board"]).encode()).hexdigest() != "a78789af64d57eaf0a7f016258bbff42648af1995a0ad516ee39d0a75725b330":
        raise Failed(f"With random_coordinates.seed = 483920, the board after place_mice_nd is wrong for the dimensions {dims} and 4,000 mice. It is too large to show here. Look at the tests with smaller boards first.")


@test("ND", "a first move on a large board")
def _(lab):
    with Places(lab, 271828):
        game = lab.new_game_nd((10, 9, 10, 9), 1)
        count = lab.reveal_nd(game, (4, 4, 4, 4))
    expect(count, 8_096, "With random_coordinates.seed = 271828, dimensions (10, 9, 10, 9) and one mouse, reveal_nd(game, (4, 4, 4, 4))")
    expect(item(game["board"], (1, 1, 4, 8)), "m", "In that game, the cell at (1, 1, 4, 8)")


@test("ND", "a tiny game in one dimension")
def _(lab):
    for moves, state in [([(3,), (10,), (0,), (5,), (8,), (2,)], "won"), ([(11,), (5,), (6,), (0,)], "lost")]:
        with Places(lab, places=[(1,), (6,), (7,)]):
            game = lab.new_game_nd((12,), 3)
            results = [lab.reveal_nd(game, move) for move in moves]
        story = f"\nThis is a board with 12 cells and mice at 1, 6 and 7. The moves are {moves}."
        expect(results, [4, 4, 1, 0, 0, 0] if state == "won" else [4, 1, 1, 0], f"{story}\nCalling reveal_nd for each of them")
        same(game["board"], [1, "m", 1, 0, 0, 1, "m", "m", 1, 0, 0, 0], 'game["board"]', story)
        same(game["visible"], [i in ((0, 2, 3, 4, 5, 8, 9, 10, 11) if state == "won" else (5, 6, 8, 9, 10, 11)) for i in range(12)], 'game["visible"]', story)
        expect(game["state"], state, f"{story}\ngame['state']")


@test("ND", "whole games, first half")
def _(lab):
    play_all(lab, EXPECTED["nd"][:4])


@test("ND", "whole games, second half")
def _(lab):
    play_all(lab, EXPECTED["nd"][4:])


def check_toggle(lab, flat):
    kit = Lab(lab, flat)
    for mice in (0, 1):
        game = kit.new((1, 1), mice)
        for number in range(6):
            on = number % 2 == 0
            got = kit.at("toggle_bed", game, (0, 0))
            if got is not on:
                raise Failed(f"On a board with one cell, call {number + 1} of toggle_bed_{kit.name} returned {short(got)}, but it should be {on}.")
            same(kit.call("render", game), [["B" if on else "_"]], f"The result of render_{kit.name}, after {number + 1} calls to toggle_bed_{kit.name} on a board with one cell,")
            for key, want in [("board", [[0]]), ("visible", [[False]]), ("state", "ongoing")]:
                same(game[key], want, f"game[{key!r}] after toggle_bed_{kit.name}")
    with Places(lab, places=[(2, 1)]):
        game = kit.new((3, 2), 1)
        story = " on a board with 3 rows and 2 columns, and a mouse at (2, 1)"
        calls = [("toggle_bed", (0, 1), True), ("toggle_bed", (2, 1), True), ("reveal", (0, 1), 0), ("reveal", (0, 0), 3), ("toggle_bed", (0, 0), None),
                 ("reveal", (0, 1), 0), ("reveal", (2, 1), 0), ("toggle_bed", (2, 1), False), ("toggle_bed", (0, 1), False), ("reveal", (0, 1), 1),
                 ("reveal", (2, 0), 1), ("toggle_bed", (2, 1), None), ("reveal", (2, 1), 0), ("toggle_bed", (2, 1), None)]
        so_far = []
        for name, place, want in calls:
            so_far.append(kit.code(name, place))
            got = kit.at(name, game, place)
            if got is not want:
                raise Failed(f"The last of these calls returned {short(got)}, but it should be {want}{story}:\n" + "\n".join(so_far))


@test("Beds", "toggle_bed_2d on tiny boards")
def _(lab):
    check_toggle(lab, True)


@test("Beds", "toggle_bed_nd on tiny boards")
def _(lab):
    check_toggle(lab, False)


@test("Beds", "whole games in 2D")
def _(lab):
    play_all(lab, EXPECTED["beds2d"], True)


@test("Beds", "whole games in ND, first half")
def _(lab):
    play_all(lab, EXPECTED["bedsnd"][:4])


@test("Beds", "whole games in ND, second half")
def _(lab):
    play_all(lab, EXPECTED["bedsnd"][4:])


@test("Beds", "several games at the same time")
def _(lab):
    take_turns(lab, EXPECTED["bedsnd"][1:5])


@test("Style", "every function has a docstring")
def _(lab):
    missing = [name for name, value in vars(lab).items() if type(value).__name__ == "function" and value.__module__ == lab.__name__ and not value.__doc__]
    if missing:
        raise Failed(f"These functions do not have a docstring yet: {', '.join(missing)}")
