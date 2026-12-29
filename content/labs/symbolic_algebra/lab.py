"""
Lab: Symbolic Algebra
"""
import doctest


# You can change these classes, and add as many new classes and functions as you like.


class Expr:
    """
    Any symbolic expression. All the other classes inherit from this one.
    """


class Var(Expr):
    """
    A variable. The attribute name is a string.
    """

    def __init__(self, name):
        """
        Make a variable with the given name, and store it in self.name.
        """
        self.name = name

    def __str__(self):
        return self.name

    def __repr__(self):
        return f"Var('{self.name}')"


class Num(Expr):
    """
    A number. The attribute n is an int or a float.
    """

    def __init__(self, n):
        """
        Make an expression for the number n, and store it in self.n.
        """
        self.n = n

    def __str__(self):
        return str(self.n)

    def __repr__(self):
        return f"Num({self.n})"


if __name__ == "__main__":
    # "Run lab.py" on the site runs this part. The tests skip it.
    # It checks the examples in your docstrings.
    doctest.testmod(optionflags=doctest.NORMALIZE_WHITESPACE | doctest.ELLIPSIS)
