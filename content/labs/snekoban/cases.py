"""Tests for the Snekoban lab. Run them all with: pytest test.py"""
import copy
import json

from labs import Failed, test

with open("expected.json", encoding="utf-8") as file:
    EXPECTED = json.load(file)

SYMBOLS = {"#": ["wall"], " ": [], "$": ["computer"], ".": ["target"], "@": ["player"], "*": ["target", "computer"], "+": ["target", "player"]}


def board(rows):
    """Turn rows of symbols, which are easy to read, into a full board."""
    return [[SYMBOLS[symbol][:] for symbol in row] for row in rows]


def as_json(level):
    return "[\n" + ",\n".join("  " + json.dumps(row) for row in level) + "\n]"


HELP = "\nTo look at this board yourself, load it in the game page (section 3.4)."


def compare(got, want, when):
    """Compare two boards, ignoring the order of the objects inside a cell."""
    if not isinstance(got, list) or len(got) != len(want) or any(len(a) != len(b) for a, b in zip(got, want)):
        raise Failed(f"{when}, dump_game returned a board of the wrong size: {str(got)[:200]}")
    for r, (got_row, want_row) in enumerate(zip(got, want)):
        for c, (got_cell, want_cell) in enumerate(zip(got_row, want_row)):
            if sorted(got_cell) != sorted(want_cell):
                raise Failed(f"{when}, the cell at row {r}, column {c} holds {got_cell}, but it should hold {want_cell}.")


def after(rows, player, computers):
    """The board that rows describes, with the player and computers moved."""
    level = [[[name for name in cell if name in ("wall", "target")] for cell in row] for row in board(rows)]
    level[player[0]][player[1]].append("player")
    for r, c in computers:
        level[r][c].append("computer")
    return level


def simulate(lab, case):
    """Play a whole game, and check the board and the victory after each step."""
    level = board(case["rows"])
    game = lab.make_new_game(level)
    if level != board(case["rows"]):
        raise Failed("make_new_game changed the board that it was given.")
    compare(lab.dump_game(game), level, "Right after make_new_game")
    for number, (move, (player, computers, won)) in enumerate(zip(case["moves"], case["steps"]), 1):
        before, original = lab.dump_game(copy.deepcopy(game)), copy.deepcopy(game)
        stepped = lab.step_game(game, move)
        if game != original:
            raise Failed("step_game changed the game that it was given. It should return a new one instead.")
        when = f'In step {number}, moving "{move}"'
        shown = f"\nThe board before this step was:\n{as_json(before)}{HELP}"
        try:
            compare(lab.dump_game(stepped), after(case["rows"], player, computers), when)
        except Failed as err:
            raise Failed(str(err) + shown) from None
        original = copy.deepcopy(stepped)
        got = lab.victory_check(stepped)
        if stepped != original:
            raise Failed("victory_check changed the game that it was given.")
        if got is not won:
            raise Failed(f"After step {number}, victory_check returned {got!r}, but it should be {won}.\nThe board is:\n{as_json(lab.dump_game(stepped))}{HELP}")
        game = stepped


@test("Rules", "moving in an open room")
def _(lab):
    simulate(lab, EXPECTED["units"]["moving in an open room"])


@test("Rules", "walls stop the player")
def _(lab):
    simulate(lab, EXPECTED["units"]["walls stop the player"])


@test("Rules", "pushing one computer")
def _(lab):
    simulate(lab, EXPECTED["units"]["pushing one computer"])


@test("Rules", "two computers in a row do not move")
def _(lab):
    simulate(lab, EXPECTED["units"]["two computers in a row do not move"])


@test("Rules", "walking over targets")
def _(lab):
    simulate(lab, EXPECTED["units"]["walking over targets"])


@test("Rules", "a computer can leave its target")
def _(lab):
    simulate(lab, EXPECTED["units"]["a computer can leave its target"])


@test("Rules", "no targets means no victory")
def _(lab):
    simulate(lab, EXPECTED["units"]["no targets means no victory"])


@test("Rules", "winning games from start to finish")
def _(lab):
    for case in EXPECTED["wins"]:
        simulate(lab, case)


@test("Rules", "random games, first group")
def _(lab):
    for case in EXPECTED["random"][:12]:
        simulate(lab, case)


@test("Rules", "random games, second group")
def _(lab):
    for case in EXPECTED["random"][12:]:
        simulate(lab, case)


@test("Rules", "several games at the same time")
def _(lab):
    cases = EXPECTED["random"][:6]
    games = [lab.make_new_game(board(case["rows"])) for case in cases]
    for number in range(20):
        for i, case in enumerate(cases):
            move, (player, computers, _) = case["moves"][number], case["steps"][number]
            first, second = lab.step_game(games[i], move), lab.step_game(games[i], move)
            when = f"With {len(cases)} games in progress, in step {number + 1} of game {i + 1}"
            for stepped in (first, second):
                compare(lab.dump_game(stepped), after(case["rows"], player, computers), when)
            games[i] = first


def check_solver(lab, group):
    for name, length in EXPECTED["lengths"].items():
        if not name.startswith(group):
            continue
        with open(f"puzzles/{name}.json", encoding="utf-8") as file:
            game = lab.make_new_game(json.load(file))
        moves = lab.solve_puzzle(game)
        if length is None or moves is None:
            if moves is not length:
                raise Failed(f"solve_puzzle on {name} returned {str(moves)[:200]}, but {'it cannot be solved, so the result should be None' if length is None else f'it can be solved in {length} moves'}.")
            continue
        if not isinstance(moves, list):
            raise Failed(f"solve_puzzle on {name} returned {str(moves)[:200]}. It should be a list.")
        for number, move in enumerate(moves):
            if lab.victory_check(game):
                raise Failed(f"The solution for {name} goes on after the game is already won, at move {number}.")
            game = lab.step_game(game, move)
        if not lab.victory_check(game):
            raise Failed(f"The moves that solve_puzzle returned for {name} do not win the game: {moves}")
        if len(moves) != length:
            raise Failed(f"The solution for {name} has {len(moves)} moves, but there is one with {length}.")


@test("Solver", "tiny puzzles")
def _(lab):
    check_solver(lab, "tiny")


@test("Solver", "small puzzles, first half")
def _(lab):
    check_solver(lab, "small_0")


@test("Solver", "small puzzles, second half")
def _(lab):
    check_solver(lab, "small_1")


@test("Solver", "medium puzzles 1 to 4")
def _(lab):
    for number in range(1, 5):
        check_solver(lab, f"medium_0{number}")


@test("Solver", "medium puzzles 5 to 8")
def _(lab):
    for number in range(5, 9):
        check_solver(lab, f"medium_0{number}")


@test("Solver", "large puzzles")
def _(lab):
    check_solver(lab, "large_01")
    check_solver(lab, "large_02")


@test("Solver", "a very large puzzle")
def _(lab):
    check_solver(lab, "large_03")


@test("Solver", "another very large puzzle")
def _(lab):
    check_solver(lab, "large_04")
