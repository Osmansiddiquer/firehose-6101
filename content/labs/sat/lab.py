"""
Lab: SAT Solver
"""
import doctest
import sys

sys.setrecursionlimit(4_000)


def satisfying_assignment(formula):
    """
    Return a dictionary that gives variables a value (True or False), so that
    the CNF formula is satisfied. If that is not possible, return None. The
    formula is not changed.

    >>> satisfying_assignment([])
    {}
    >>> T, F = True, False
    >>> x = satisfying_assignment([[('a', T), ('b', F), ('c', T)]])
    >>> x.get('a', None) is T or x.get('b', None) is F or x.get('c', None) is T
    True
    >>> satisfying_assignment([[('a', T)], [('a', F)]])
    """
    raise NotImplementedError


def boolify_scheduling_problem(student_preferences, room_capacities):
    """
    Turn the problem of giving each student a room into a CNF formula, which
    satisfying_assignment can then solve. The lab page describes the formula.

    student_preferences: a dictionary that maps the name of each student to the
                         set of rooms (strings) that the student would accept
    room_capacities: a dictionary that maps the name of each room to a positive
                     integer, the number of students who fit in it

    No name contains an underscore. The dictionaries are not changed.
    """
    raise NotImplementedError


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # It checks the examples in the docstrings.
    doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS)
