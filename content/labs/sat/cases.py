"""Tests for the SAT Solver lab. Run them all with: pytest test.py"""
import copy
import json

from labs import Failed, short, test

with open("formulas.json", encoding="utf-8") as file:
    DATA = json.load(file)


def literal(number):
    """The files store a literal as a number: 3 is ('x3', True), -3 is ('x3', False)."""
    return (f"x{abs(number)}", number > 0)


def cell(number):
    """In the sudokus, the variable 'r0_c4_v7' means: there is a 7 in row 0, column 4."""
    place, value = divmod(abs(number) - 1, 9)
    return (f"r{place // 9}_c{place % 9}_v{value + 1}", number > 0)


def solve(lab, formula, want, name=""):
    """Check the result of satisfying_assignment for one formula."""
    given = copy.deepcopy(formula)
    got = lab.satisfying_assignment(given)
    call = f"satisfying_assignment({name or short(formula, 600)})"
    if given != formula:
        raise Failed(f"{call} changed the formula that it was given.")
    if not want:
        if got is not None:
            raise Failed(f"{call} returned {short(got)}, but this formula cannot be satisfied. The result should be None.")
        return None
    if not isinstance(got, dict):
        raise Failed(f"{call} returned {short(got)}, but this formula can be satisfied. The result should be a dictionary.")
    for clause in formula:
        if not any(variable in got and got[variable] == value for variable, value in clause):
            raise Failed(f"{call} returned {short(got, 400)}\nBut then this clause is not satisfied: {short(clause, 400)}")
    return got


def solve_in_all_orders(lab, name):
    """The order of the clauses and of the literals must not matter."""
    case = DATA["formulas"][name]
    formula = [[literal(number) for number in clause] for clause in case["clauses"]]
    turned = [clause[::-1] for clause in formula]
    for version in (formula, turned, sorted(turned), formula[::-1], sorted(formula, key=len)):
        solve(lab, version, case["sat"], f"formula {name!r}" if len(formula) > 10 else "")


T, F = True, False


def mirrored(formula):
    """The same formula with every True and False exchanged, for solvers that try False first."""
    return [[(variable, not value) for variable, value in clause] for clause in formula]


# If p is True, everything goes wrong. If p is False, so is q.
WRONG_GUESS = [[("p", T), ("q", F)], [("p", F), ("r", T)], [("p", F), ("q", T), ("r", F)], [("q", F), ("r", F)]]


@test("Solver", "one wrong guess")
def _(lab):
    solve(lab, [], True)
    solve(lab, WRONG_GUESS, True)
    solve(lab, mirrored(WRONG_GUESS), True)
    solve(lab, [[("s", F), ("s", T)]] + WRONG_GUESS + [[("t", T), ("s", T), ("s", F)]], True)


@test("Solver", "two wrong guesses in a row")
def _(lab):
    formula = [[("p", T), ("t", T)], [("p", T), ("q", T), ("t", F)]]
    formula += [[("p", F), ("q", first), ("r", second)] for first in (T, F) for second in (T, F)]
    solve(lab, formula, True)
    solve(lab, mirrored(formula), True)
    solve(lab, [[("s", T), ("t", F)]] + formula, True)


@test("Solver", "the same literal more than once")
def _(lab):
    solve(lab, [clause + clause[::-1] for clause in WRONG_GUESS], True)
    solve(lab, [[("s", F), ("s", F)], [("s", T), ("s", T), ("t", T), ("t", T)]], True)


@test("Solver", "two clauses")
def _(lab):
    solve_in_all_orders(lab, "two clauses")


@test("Solver", "four clauses")
def _(lab):
    solve_in_all_orders(lab, "four clauses")


@test("Solver", "six clauses")
def _(lab):
    solve_in_all_orders(lab, "six clauses")


@test("Solver", "one hundred short clauses")
def _(lab):
    solve_in_all_orders(lab, "one hundred short clauses")


@test("Solver", "each pair is different")
def _(lab):
    solve_in_all_orders(lab, "each pair is different")


@test("Solver", "eight clauses, no solution")
def _(lab):
    solve_in_all_orders(lab, "eight clauses, no solution")


@test("Solver", "eight short clauses")
def _(lab):
    solve_in_all_orders(lab, "eight short clauses")


@test("Solver", "1,000 clauses with 20 variables")
def _(lab):
    solve_in_all_orders(lab, "1,000 clauses with 20 variables")


@test("Solver", "100 long clauses")
def _(lab):
    solve_in_all_orders(lab, "100 long clauses")


@test("Solver", "1,000 long clauses")
def _(lab):
    solve_in_all_orders(lab, "1,000 long clauses")


@test("Solver", "1,000 longer clauses")
def _(lab):
    solve_in_all_orders(lab, "1,000 longer clauses")


@test("Solver", "10,000 clauses with 1,000 variables")
def _(lab):
    solve_in_all_orders(lab, "10,000 clauses with 1,000 variables")


def check_sudoku(lab, board):
    formula = [[cell(number) for number in clause] for clause in DATA["sudoku"]]
    formula += [[(f"r{r}_c{c}_v{value}", True)] for r, row in enumerate(board) for c, value in enumerate(row) if value]
    solve(lab, formula, True, "a formula for a sudoku")


@test("Solver", "sudoku, easy")
def _(lab):
    check_sudoku(lab, DATA["boards"][0])


@test("Solver", "sudoku, medium")
def _(lab):
    check_sudoku(lab, DATA["boards"][1])


@test("Solver", "sudoku, hard")
def _(lab):
    check_sudoku(lab, DATA["boards"][2])


def schedule(lab, students, rooms, possible):
    """Run both functions, and check the rooms that the students get."""
    students = {student: set(wanted) for student, wanted in students.items()}
    given = copy.deepcopy(students), copy.deepcopy(rooms)
    problem = f"\nThe students are {students}\nand the rooms are {rooms}."
    formula = lab.boolify_scheduling_problem(*given)
    if given != (students, rooms):
        raise Failed("boolify_scheduling_problem changed the dictionaries that it was given.")
    if not isinstance(formula, list):
        raise Failed(f"boolify_scheduling_problem returned {short(formula)}. It should be a list of clauses.{problem}")
    for clause in formula:
        for item in clause:
            if len(item) != 2 or not isinstance(item[1], bool) or item[0] not in {f"{student}_{room}" for student in students for room in rooms}:
                raise Failed(f"The formula from boolify_scheduling_problem has the literal {item!r}. A literal should look like ('Bea_library', True), with a student and a room from the problem.{problem}")
    got = lab.satisfying_assignment(formula)
    if not possible:
        if got is not None:
            raise Failed(f"There is no way to give everybody a room, but the formula can be satisfied, with {short(got, 500)}{problem}")
        return
    if got is None:
        raise Failed(f"The formula cannot be satisfied, but it is possible to give everybody a room.{problem}")
    placed = {}
    for variable, value in got.items():
        if value:
            student, room = variable.split("_")
            placed.setdefault(student, []).append(room)
    for student, wanted in students.items():
        if len(placed.get(student, [])) != 1:
            raise Failed(f"{student} should get exactly one room, but gets {placed.get(student, [])}.{problem}")
        if placed[student][0] not in wanted:
            raise Failed(f"{student} gets the room {placed[student][0]!r}, but accepts only {wanted}.{problem}")
    for room, size in rooms.items():
        inside = [student for student in students if placed[student] == [room]]
        if len(inside) > size:
            raise Failed(f"The room {room!r} has place for {size}, but these students are in it: {inside}.{problem}")


@test("Scheduling", "tiny problems")
def _(lab):
    schedule(lab, {"Rosa": ["cellar", "tower"]}, {"cellar": 0, "tower": 1}, True)
    schedule(lab, {"Rosa": ["tower"], "Sam": ["tower"]}, {"cellar": 2, "tower": 1}, False)
    schedule(lab, {"Rosa": ["cellar"], "Sam": ["barn", "cellar"], "Tess": ["barn", "tower"]}, {"cellar": 1, "tower": 1, "barn": 1}, True)


def schedule_from_file(lab, name):
    with open(f"schedules/{name}.json", encoding="utf-8") as file:
        schedule(lab, **json.load(file))


@test("Scheduling", "three students")
def _(lab):
    schedule_from_file(lab, "three_students")


@test("Scheduling", "ten students")
def _(lab):
    schedule_from_file(lab, "ten_students")


@test("Scheduling", "ten students again")
def _(lab):
    schedule_from_file(lab, "ten_students_again")


@test("Scheduling", "fifteen students")
def _(lab):
    schedule_from_file(lab, "fifteen_students")


@test("Scheduling", "seventeen students")
def _(lab):
    schedule_from_file(lab, "seventeen_students")
