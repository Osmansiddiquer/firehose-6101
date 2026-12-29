"""
LISP Interpreter, Part 1
"""
import doctest
import sys

from scheme_utils import (
    SchemeEvaluationError,
    SchemeNameError,
    SchemeREPL,
    number_or_symbol,
)

sys.setrecursionlimit(20_000)

# Do not add any other imports.


# Tokenizer


def tokenize(source):
    r"""
    Split a program into a list of strings, its tokens. Whitespace and
    comments are not part of the result.

    >>> tokenize("  total ")
    ['total']
    >>> tokenize("(half (of 9.5))")
    ['(', 'half', '(', 'of', '9.5', ')', ')']
    >>> tokenize("(a ; not this )\n b)")
    ['(', 'a', 'b', ')']
    """
    raise NotImplementedError


# Parser


def parse(tokens):
    """
    Turn a list of tokens into a tree:
        * a symbol becomes a string
        * a number becomes an int or a float
        * an S-expression becomes a list

    The function number_or_symbol is useful here.

    >>> parse(['total'])
    'total'
    >>> parse(['9.5'])
    9.5
    >>> parse(['(', 'half', '(', 'of', '9.5', ')', ')'])
    ['half', ['of', 9.5]]
    """
    raise NotImplementedError


# Evaluator


def evaluate(tree):
    """
    Evaluate an expression that was returned by parse, following the rules of
    Scheme, and return its value.

    >>> evaluate(7.25)
    7.25
    >>> evaluate(['*', 2, ['+', 1, 3, 1], 4])
    40
    """
    raise NotImplementedError


# Built-in functions


def builtin_mul(*args):
    """
    Return the product of two or more numbers.

    >>> builtin_mul(5, 3)
    15
    >>> builtin_mul(5, 3, -2)
    -30
    """
    product = args[0]
    for number in args[1:]:
        product = product * number
    return product


SCHEME_BUILTINS = {
    "+": lambda *args: sum(args),
    "*": builtin_mul,
}


if __name__ == "__main__":
    run_doctest = True
    run_repl = False

    if run_doctest:
        # This checks one function. Use doctest.testmod() to check all of them.
        doctest.run_docstring_examples(tokenize, globals())

    if run_repl:
        SchemeREPL(sys.modules[__name__], verbose=True, repl_frame=None).cmdloop()
