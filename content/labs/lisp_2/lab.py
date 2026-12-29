"""
LISP Interpreter, Part 2
"""

# >>> Replace this line with your code from Part 1. The button above the editor can do it.


if __name__ == "__main__":
    import doctest
    import sys

    from scheme_utils import SchemeREPL

    run_doctest = True
    run_repl = False

    if run_doctest:
        doctest.testmod()

    if run_repl:
        SchemeREPL(sys.modules[__name__], verbose=True, repl_frame=make_initial_frame()).cmdloop()
