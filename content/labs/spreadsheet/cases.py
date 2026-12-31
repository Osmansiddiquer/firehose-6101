"""Tests for the Frugal Sheets lab. Run them all with: pytest test.py"""
from labs import Failed, expect, short, test


def fails(lab, error, action, call):
    """The action has to raise the exception with this name."""
    wanted = getattr(lab, error)
    try:
        result = action()
    except wanted:
        return
    raise Failed(f"{call} should raise {error}, but it returned {short(result)}.")


def fails_to_set(lab, error, sheet, name, formula):
    fails(lab, error, lambda: sheet.__setitem__(name, formula), f's["{name}"] = {formula!r}')


def fails_to_delete(lab, sheet, name):
    fails(lab, "IllegalOperation", lambda: sheet.__delitem__(name), f'del s["{name}"]')


def fill(lab, **formulas):
    """Make a spreadsheet, and set these formulas in this order."""
    sheet = lab.Spreadsheet()
    for name, formula in formulas.items():
        sheet[name] = formula
    return sheet


def values(sheet, **wanted):
    """Check the values of some cells."""
    for name, value in wanted.items():
        cell = sheet[name]
        if cell is None:
            raise Failed(f's["{name}"] is None, but there should be a cell.')
        if cell.value != value:
            everything = {cell.name: cell.formula for cell in sheet.cells.values()}
            raise Failed(f's["{name}"].value is {short(cell.value)}, but it should be {short(value)}.\nThe formulas in the spreadsheet are {short(everything, 500)}')


@test("Cells", "a cell on its own")
def _(lab):
    sheet = lab.Spreadsheet()
    cell = lab.Cell("D4", sheet)

    def look(formula, value):
        expect(cell.name, "D4", 'the name of Cell("D4", s)')
        if cell.sheet is not sheet:
            raise Failed('The attribute sheet of Cell("D4", s) should be s.')
        expect(cell.formula, formula, "the formula of the cell")
        expect(cell.value, value, "the value of the cell")

    look("0", 0)
    cell.set_formula("6 * 7")
    look("6 * 7", 0)
    expect(cell.update_value(), 42, "update_value(), after set_formula('6 * 7')")
    look("6 * 7", 42)
    expect(cell.update_and_propagate(), {"D4": 42}, "update_and_propagate(), after set_formula('6 * 7')")
    cell.set_formula("sorted('cab')")
    look("sorted('cab')", 42)
    expect(cell.update_and_propagate(), {"D4": ["a", "b", "c"]}, """update_and_propagate(), after set_formula("sorted('cab')")""")
    look("sorted('cab')", ["a", "b", "c"])


@test("Cells", "names of cells")
def _(lab):
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    columns = list(letters) + [a + b for a in letters for b in letters] + [a + b + "X" for a in letters for b in letters]
    for column in columns:
        for row in (0, 1, 8, 31, 77, 123456):
            for zeros in ("", "0", "000"):
                name = f"{column}{zeros}{row}"
                expect(lab.split_column_and_row(name), (column, row), f'split_column_and_row("{name}")')
    for name in ("", "7", "B", "BC", " B7", "B7 ", "7B", "B7C", "7B7", "b7", "Bc7", "B-7", "B 7", "B7.0", "É7", "🐸7", "B🐸", "B_", "_7"):
        fails(lab, "BadCellName", lambda name=name: lab.split_column_and_row(name), f"split_column_and_row({name!r})")


@test("Cells", "adding and removing cells")
def _(lab):
    sheet = lab.Spreadsheet()
    expect("C5" in sheet, False, '"C5" in s, in an empty spreadsheet')
    expect(sheet["C5"], None, 's["C5"], in an empty spreadsheet')
    sheet["C5"] = "12"
    expect("C5" in sheet, True, '"C5" in s, after s["C5"] = "12"')
    expect(set(sheet.cells), {("C", 5)}, 'the keys of s.cells, after s["C5"] = "12"')
    if sheet.cells["C", 5] is not sheet["C5"]:
        raise Failed('s.cells["C", 5] and s["C5"] should be the same cell.')
    expect(sheet["C5"].formula, "12", 's["C5"].formula')
    expect(sheet["C5"].value, 12, 's["C5"].value')
    del sheet["C005"]
    expect("C5" in sheet, False, '"C5" in s, after del s["C005"]')
    expect(sheet["C5"], None, 's["C5"], after del s["C005"]')
    expect(sheet.cells, {}, 's.cells, after del s["C005"]')


@test("Cells", "a small spreadsheet")
def _(lab):
    sheet = fill(lab, B2="5 + 5", B3="'tea' + 'pot'")
    values(sheet, B2=10, B3="teapot")
    sheet["B2"] = "[1, 'two', 3.0]"
    values(sheet, B2=[1, "two", 3.0], B3="teapot")
    if sheet["B3"] is not sheet["B0003"]:
        raise Failed('s["B3"] and s["B0003"] should be the same cell.')
    for call in ("[1, 'two']", "2B", "b2"):
        fails(lab, "BadCellName", lambda call=call: sheet[call], f"s[{call!r}]")
    fails_to_set(lab, "BadCellName", sheet, "2B", "1")
    fails(lab, "BadCellName", lambda: "B" in sheet, '"B" in s')
    fails_to_delete(lab, sheet, "B4")
    fails_to_delete(lab, sheet, "D2")
    del sheet["B2"]
    expect("B2" in sheet, False, '"B2" in s, after del s["B2"]')
    expect(sheet["B2"], None, 's["B2"], after del s["B2"]')
    fails_to_delete(lab, sheet, "B2")
    sheet["B2"] = "8"
    values(sheet, B2=8, B3="teapot")


@test("Dependencies", "one cell depends on another")
def _(lab):
    sheet = fill(lab, A1="6", A2="A1 + 4")
    values(sheet, A1=6, A2=10)
    sheet["A1"] = "7"
    values(sheet, A1=7, A2=11)
    sheet["A2"] = "A1 * A1"
    values(sheet, A1=7, A2=49)
    sheet = fill(lab, K9="K8 + 1")
    values(sheet, K8=0, K9=1)
    sheet["K8"] = "5"
    values(sheet, K9=6)


@test("Dependencies", "values of any kind")
def _(lab):
    sheet = fill(lab, A1="'ha'", A2="A1 * 3", F1="lambda n: n[::-1]", F2="F1(A2)", G1="[A1, A2, F2]", G2="G1[E1]")
    values(sheet, A2="hahaha", F2="ahahah", G2="ha")
    expect(str(sheet["A2"]), "'hahaha'", 'str(s["A2"])')
    sheet["E1"] = "2"
    values(sheet, G2="ahahah")
    sheet["F1"] = "lambda n: len(n)"
    values(sheet, F2=6, G2=6)
    sheet["A1"] = "'hey'"
    values(sheet, A2="heyheyhey", F2=9, G1=["hey", "heyheyhey", 9], G2=9)


@test("Dependencies", "a chain of cells")
def _(lab):
    sheet = fill(lab, C1="B1 + 1", B1="A1 + 1", A1="5")
    values(sheet, A1=5, B1=6, C1=7)
    sheet["A1"] = "20"
    values(sheet, C1=22)
    sheet = fill(lab, A1="4", B1="A1 - 1", C1="A1 * 10")
    sheet["A1"].set_formula("6")
    values(sheet, A1=4, B1=3, C1=40)
    expect(sheet["A1"].update_and_propagate(), {"A1": 6, "B1": 5, "C1": 60}, 's["A1"].update_and_propagate(), where B1 is "A1 - 1" and C1 is "A1 * 10"')
    values(sheet, A1=6, B1=5, C1=60)


@test("Dependencies", "a new formula replaces the old one")
def _(lab):
    sheet = fill(lab, A1="1", A2="2", B1="A1 + 100")
    expect(set(sheet["A1"].update_and_propagate()), {"A1", "B1"}, 'the keys of s["A1"].update_and_propagate()')
    sheet["B1"] = "A2 + 100"
    values(sheet, B1=102)
    expect(set(sheet["A1"].update_and_propagate()), {"A1"}, 'the keys of s["A1"].update_and_propagate(), when no cell uses A1 any more')
    sheet["A1"] = "55"
    values(sheet, B1=102)
    sheet = fill(lab, A1="3", B1="A1 + 1")
    fails_to_set(lab, "BadFormula", sheet, "A1", "3 +* 4")
    expect(sheet["A1"].formula, "3", 's["A1"].formula, after trying to set a formula that is not Python')
    values(sheet, A1=3, B1=4)
    sheet["A1"] = "8"
    values(sheet, B1=9)


@test("Dependencies", "deleting cells")
def _(lab):
    sheet = fill(lab, A1="1", B1="A1 + 1")
    fails_to_delete(lab, sheet, "A1")
    fails_to_delete(lab, sheet, "C1")
    expect("A1" in sheet, True, '"A1" in s, after trying to delete it')
    values(sheet, A1=1, B1=2)
    sheet["A1"] = "9"
    values(sheet, B1=10)
    del sheet["B1"]
    expect(sheet["A1"].update_and_propagate(), {"A1": 9}, 's["A1"].update_and_propagate(), after deleting B1')
    del sheet["A1"]
    expect("A1" in sheet, False, '"A1" in s, after deleting it')


@test("Dependencies", "many cells depend on one")
def _(lab):
    sheet = lab.Spreadsheet()
    for i in range(500):
        sheet[f"B{i}"] = f"A1 * {i}"
    expect(sheet["A1"].value, 0, 's["A1"].value')
    sheet["C1"] = "[]"
    sheet["A1"] = "C1.append('x') or 3"
    for i in range(500):
        expect(sheet[f"B0{i}"].value, 3 * i, f's["B0{i}"].value')
    expect(sheet["C1"].value, ["x"], "the list in C1, to which the formula of A1 adds something every time it is evaluated. A1 was set once. The list")


@test("Regions", "rows and columns")
def _(lab):
    sheet = fill(lab, AB4="'c'", C4="'a'", Y4="'b'", A1="_4")
    values(sheet, A1=("a", "b", "c"))
    sheet = fill(lab, C100="100", C7="7", C20="20", A1="C_")
    values(sheet, A1=(7, 20, 100))
    sheet = fill(lab, A1="6", A2="4", B1="sum(A_)")
    values(sheet, B1=10)
    sheet["A2"] = "5"
    values(sheet, B1=11)
    sheet["B1"] = "sum(A_) * 2"
    values(sheet, B1=22)


@test("Regions", "cells come and go")
def _(lab):
    sheet = fill(lab, H50="sum(D_)", H51="len(D_)", H52="D_ + ('end',)")
    expect("D1" in sheet, False, '"D1" in s, when formulas use D_ but there is no cell in column D')
    values(sheet, H50=0, H51=0, H52=("end",))
    sheet["D6"] = "8"
    values(sheet, H50=8, H51=1, H52=(8, "end"))
    sheet["D70000"] = "2"
    values(sheet, H50=10, H51=2, H52=(8, 2, "end"))
    sheet["D1"] = "sum(_90)"
    values(sheet, H50=10, H51=3, H52=(0, 8, 2, "end"))
    sheet["BC90"] = "30"
    values(sheet, D1=30, H50=40, H52=(30, 8, 2, "end"))
    del sheet["D6"]
    values(sheet, H50=32, H51=2, H52=(30, 2, "end"))
    sheet["D6"] = "1"
    values(sheet, H50=33, H51=3, H52=(30, 1, 2, "end"))


@test("Regions", "deleting a cell that only a region needs")
def _(lab):
    sheet = fill(lab, A1="3", C1="A_")
    values(sheet, C1=(3,))
    del sheet["A1"]
    expect("A1" in sheet, False, '"A1" in s, after del s["A1"]')
    values(sheet, C1=())
    sheet = fill(lab, A1="3", A2="4", C3="sum(A_)", D1="A1")
    fails_to_delete(lab, sheet, "A1")
    del sheet["A2"]
    values(sheet, C3=3)


@test("Regions", "a region is no longer needed")
def _(lab):
    sheet = fill(lab, A1="3", B2="sum(A_)")
    expect(sheet["A1"].update_and_propagate(), {"A1": 3, "B2": 3}, 's["A1"].update_and_propagate(), where B2 is "sum(A_)"')
    sheet["B2"] = "12"
    expect(set(sheet["A1"].update_and_propagate()), {"A1"}, 'the keys of s["A1"].update_and_propagate(), when no cell uses the column any more')
    sheet["A1"] = "70"
    values(sheet, B2=12)


@test("Regions", "rows, columns and cells together")
def _(lab):
    sheet = fill(lab, A3="10", B3="20", E9="B_ + _3 + (A3,)", B8="4", F20="sum(E_[-1])")
    values(sheet, E9=(20, 4, 10, 20, 10), F20=64)
    sheet["B1"] = "A3 + 1"
    values(sheet, E9=(11, 20, 4, 10, 20, 10), F20=75)
    sheet["A3"] = "0"
    values(sheet, B1=1, E9=(1, 20, 4, 0, 20, 0), F20=45)


@test("Regions", "the attributes of the cells")
def _(lab):
    sheet = fill(lab, P1="5", Q1="P1 + 2", R1="P1 * 3")
    p, q, r = sheet["P1"], sheet["Q1"], sheet["R1"]

    def look(formulas, numbers, uses_p, uses_q):
        expect([p.formula, q.formula, r.formula], formulas, "the formulas of P1, Q1 and R1")
        expect([p.value, q.value, r.value], numbers, "the values of P1, Q1 and R1")
        for name, cell, wanted in (("P1", p, uses_p), ("Q1", q, uses_q)):
            found = {other.name for other in (p, q, r) if other in cell.dependents}
            expect(found, wanted, f'the cells P1, Q1 and R1 that are in s["{name}"].dependents')

    expect([p.name, q.name, r.name], ["P1", "Q1", "R1"], "the names of the cells")
    if any(cell.sheet is not sheet for cell in (p, q, r)):
        raise Failed("The attribute sheet of every cell should be the spreadsheet.")
    look(["5", "P1 + 2", "P1 * 3"], [5, 7, 15], {"Q1", "R1"}, set())
    r.set_formula("8")
    look(["5", "P1 + 2", "8"], [5, 7, 15], {"Q1"}, set())
    r.set_formula("Q1 * Q1")
    look(["5", "P1 + 2", "Q1 * Q1"], [5, 7, 15], {"Q1"}, {"R1"})
    sheet["P1"] = "1"
    look(["1", "P1 + 2", "Q1 * Q1"], [1, 3, 9], {"Q1"}, {"R1"})
    p.set_formula("0")
    look(["0", "P1 + 2", "Q1 * Q1"], [1, 3, 9], {"Q1"}, {"R1"})
    p.update_value()
    q.update_value()
    look(["0", "P1 + 2", "Q1 * Q1"], [0, 2, 9], {"Q1"}, {"R1"})
    r.update_value()
    look(["0", "P1 + 2", "Q1 * Q1"], [0, 2, 4], {"Q1"}, {"R1"})
    p.set_formula("10")
    expect(p.update_and_propagate(), {"P1": 10, "Q1": 12, "R1": 144}, 's["P1"].update_and_propagate()')
    look(["10", "P1 + 2", "Q1 * Q1"], [10, 12, 144], {"Q1"}, {"R1"})
    if "Region" not in {type(item).__name__ for item in p.dependents}:
        raise Failed('s["P1"].dependents should also contain its row and its column, which are instances of Region.')


@test("Regions", "two spreadsheets")
def _(lab):
    one, two = fill(lab, A1="4", A2="A1 + 1", B7="sum(A_)"), lab.Spreadsheet()
    expect([two["A1"], two["A2"]], [None, None], "the cells A1 and A2 in another spreadsheet, which is empty")
    two["A1"] = "50"
    two["A2"] = "A1 * 2"
    two["B7"] = "sum(A_)"
    values(one, A1=4, A2=5, B7=9)
    values(two, A1=50, A2=100, B7=150)
    one["A1"] = "0"
    values(one, A2=1, B7=1)
    values(two, A1=50, A2=100, B7=150)
    if one["A1"].dependents & two["A1"].dependents:
        raise Failed("Two spreadsheets should not share any cells or regions.")
    one["C1"] = two["C1"] = "7"
    del one["C1"]
    expect(["C1" in one, "C1" in two], [False, True], 'whether "C1" is in the two spreadsheets, after deleting it from the first')


def downstream(lab, sheet, name):
    """Return the names of the cells in ordered_downstream(), and check their order."""
    ordered = sheet[name].ordered_downstream()
    if not isinstance(ordered, list):
        raise Failed(f's["{name}"].ordered_downstream() should return a list, but it returned {short(ordered)}.')
    for i, item in enumerate(ordered):
        for before in ordered[:i + 1]:
            if before in item.dependents:
                raise Failed(f's["{name}"].ordered_downstream() contains {getattr(before, "name", before)!r} before something that it depends on.')
    names = [cell.name for cell in ordered if isinstance(cell, lab.Cell)]
    expect(sorted(set(names)), sorted(names), f'the cells in s["{name}"].ordered_downstream(). Each one should be there only once, so they')
    expect(names[:1], [name], f'the first cell in s["{name}"].ordered_downstream()')
    return names


@test("Order", "an order for the updates")
def _(lab):
    expect(downstream(lab, fill(lab, F6="21"), "F6"), ["F6"], 'the cells in s["F6"].ordered_downstream()')
    expect(downstream(lab, fill(lab, A1="1", B1="A1", C1="B1"), "A1"), ["A1", "B1", "C1"], 'the cells in s["A1"].ordered_downstream()')
    sheet = fill(lab, A1="6", B1="A1 - 1", C1="A1 * 4", D1="C1 - B1")
    names = downstream(lab, sheet, "A1")
    expect(sorted(names), ["A1", "B1", "C1", "D1"], 'the cells in s["A1"].ordered_downstream(), sorted')
    expect(names[-1], "D1", 'the last cell in s["A1"].ordered_downstream()')
    sheet = fill(lab, **{f"B{i}": "A1 + 1" for i in range(12)}, A1="0")
    expect(sorted(downstream(lab, sheet, "A1")), sorted(["A1"] + [f"B{i}" for i in range(12)]), 'the cells in s["A1"].ordered_downstream(), sorted')
    sheet = fill(lab, A1="8", K1="sum(D_)", D2="A1", D7="D4", D4="E1")
    values(sheet, K1=8)
    expect(downstream(lab, sheet, "A1"), ["A1", "D2", "K1"], 'the cells in s["A1"].ordered_downstream()')
    expect(downstream(lab, sheet, "E1"), ["E1", "D4", "D7", "K1"], 'the cells in s["E1"].ordered_downstream()')


@test("Order", "every cell is updated only once")
def _(lab):
    sheet = fill(lab, Z1="[]", A1="6", B1="A1 - 1", C1="A1 * 4", D1="Z1.append(0) or C1 - B1")
    values(sheet, D1=19)
    before = len(sheet["Z1"].value)
    sheet["A1"] = "9"
    values(sheet, D1=28)
    expect(len(sheet["Z1"].value) - before, 1, "the number of times D1 was evaluated, when A1 got a new formula. It")


@test("Order", "cycles")
def _(lab):
    fails_to_set(lab, "CyclicalDefinition", lab.Spreadsheet(), "A1", "A1 + 1")
    fails_to_set(lab, "CyclicalDefinition", fill(lab, M1="1", M2="M1 + 1"), "M1", "M2")
    sheet = lab.Spreadsheet()
    for i in range(1, 101):
        sheet[f"A{i}"] = f"A{i - 1} + 2"
    values(sheet, A100=200)
    fails_to_set(lab, "CyclicalDefinition", sheet, "A0", "A100")
    sheet = fill(lab, G2="5", G8="20")
    fails_to_set(lab, "CyclicalDefinition", sheet, "G5", "max(G_)")
    sheet["G5"] = "G8 / G2"
    values(sheet, G5=4.0)
    sheet["G2"] = "10"
    values(sheet, G5=2.0)
    sheet = fill(lab, H3="7", K6="len(H_)")
    fails_to_set(lab, "CyclicalDefinition", sheet, "H4", "K6 - 2")
    sheet["F9"] = "14"
    values(sheet, F9=14)


@test("Order", "a wide spreadsheet")
def _(lab):
    everything = f"[{', '.join(f'B{i}' for i in range(600))}]"
    sheet = fill(lab, A1="0", Z1="[]")
    for i in range(600):
        sheet[f"B{i}"] = f"A1 + {i}"
    sheet["C1"] = f"Z1.append(0) or sum({everything})"
    values(sheet, C1=179700)
    before = len(sheet["Z1"].value)
    sheet["A1"] = "1"
    values(sheet, C1=180300)
    expect(len(sheet["Z1"].value) - before, 1, "the number of times C1 was evaluated. It depends on 600 cells, which all depend on A1, and A1 got a new formula. The number")


@test("Order", "a deep spreadsheet")
def _(lab):
    # Each level has two cells, and both use both of the cells above.
    sheet = fill(lab, A0="1", B0="0")
    for i in range(1, 60):
        sheet[f"A{i}"] = f"A{i - 1} + B{i - 1}"
        sheet[f"B{i}"] = f"A{i - 1} - B{i - 1}"
    values(sheet, A40=2 ** 20, B40=0)
    sheet["A0"] = "3"
    values(sheet, A40=3 * 2 ** 20, B40=0)


@test("Order", "a spreadsheet like a tree")
def _(lab):
    names = "ABCDEFG"
    sheet = fill(lab, A0="0")
    for level in range(1, 7):
        for i in range(3 ** level):
            sheet[f"{names[level]}{i}"] = f"{names[level - 1]}{i // 3} + 1"
    values(sheet, G0=6, G700=6)
    sheet["A0"] = "10"
    values(sheet, G0=16, G700=16)
