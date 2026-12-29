"""
Lab: Frugal Sheets
"""
import ast
import doctest
import re

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"


class BadFormula(Exception):
    """The formula is not a Python expression."""


class BadCellName(Exception):
    """The name does not look like the name of a cell."""


class IllegalOperation(Exception):
    """This cannot be done with the spreadsheet at the moment."""


class CyclicalDefinition(Exception):
    """A cell depends on itself."""


# ---- Helper functions. They are complete, and you do not have to change them. ----


def cell_name_sorter(name):
    """
    A key function for sorted, min, max and so on, to put cells into the order
    that they have in the spreadsheet. The name is a string such as "AB12", or
    a tuple such as ("AB", 12).

    >>> sorted(["C12", "C3", "C100"], key=cell_name_sorter)
    ['C3', 'C12', 'C100']
    >>> sorted([("AA", 1), ("Z", 1), ("B", 1)], key=cell_name_sorter)
    [('B', 1), ('Z', 1), ('AA', 1)]
    """
    column, row = split_column_and_row(name) if isinstance(name, str) else name
    position = 0
    for letter in column:
        position = position * len(LETTERS) + LETTERS.index(letter) + 1
    return position, row


def get_sources(formula_str):
    """
    Return a set with all the names of cells and regions in a formula, which is
    a string with a Python expression.

    >>> sorted(get_sources("A1 + max(B2, A1) * size"))
    ['A1', 'B2']
    >>> sorted(get_sources("sum(C_) + len(_7)"))
    ['C_', '_7']
    """
    try:
        tree = ast.parse(formula_str.strip(), mode="eval")
    except SyntaxError as error:
        raise BadFormula(f"this is not a Python expression: {formula_str!r}") from error
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return {
        name for name in names
        if re.fullmatch("[A-Z]+[0-9]+|[A-Z]+_|_[0-9]+|[A-Z]+[0-9]+_[A-Z]+[0-9]+", name)
    }


# ---- The spreadsheet ----


def split_column_and_row(name):
    """
    Split the name of a cell (a string with one or more upper-case letters,
    and then one or more digits) into a tuple (column, row). The column is a
    string with the letters, and the row is an int.

    Raise a BadCellName exception if the name does not have this form.
    """
    raise NotImplementedError


class Cell:
    def __init__(self, name, sheet):
        self.name = name
        self.sheet = sheet
        self.value = 0
        self.formula = "0"

    def set_formula(self, formula):
        """
        Change the formula of this cell to the given string.
        """
        raise NotImplementedError

    def update_value(self):
        """
        Evaluate the formula of this cell, and change its value to the result.
        Return the new value.
        """
        raise NotImplementedError

    def update_and_propagate(self):
        """
        Update the value of this cell. Return a dictionary that maps the name
        of the cell to its new value.
        """
        raise NotImplementedError

    def __str__(self):
        return repr(self.value)


class Spreadsheet:
    def __init__(self):
        self.cells = {}

    def __getitem__(self, name):
        """
        Return the Cell with the given name, or None if there is no such cell
        in the spreadsheet.

        Raise a BadCellName exception if the name is not valid.
        """
        raise NotImplementedError

    def __setitem__(self, name, formula):
        """
        Change the formula of the cell with the given name to the given string,
        and update its value. If there is no such cell yet, make one first.

        Raise a BadCellName exception if the name is not valid.
        """
        raise NotImplementedError

    def __contains__(self, name):
        """
        Return True if there is a cell with the given name in the spreadsheet,
        and False if not.

        Raise a BadCellName exception if the name is not valid.
        """
        raise NotImplementedError

    def __delitem__(self, name):
        """
        Remove the cell with the given name from the spreadsheet.

        Raise a BadCellName exception if the name is not valid.
        """
        raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # It checks the examples in the docstrings.
    doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS)
