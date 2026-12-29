"""
Runs the small programs in test_inputs. Each line has one expression, and a
comment with the result that it should have:

    (+ 2 3)  ; => 5

All the lines of a file are evaluated in order, in the same frame. A result of
"something" means that any value is fine, as long as there is no error.
"""
import os

from labs import Failed
from meter import explain_error
from scheme_utils import SchemeError

FOLDER = "test_inputs"


def no_eval(lab):
    """Make eval and exec fail in lab.py."""
    def forbidden(*args, **kwargs):
        raise Failed("Do not use eval or exec in this lab.")
    lab.eval = lab.exec = forbidden


def describe(lab, value):
    """Write a result as text, so that it can be compared."""
    if isinstance(value, float):
        return repr(round(value, 6) + 0.0)
    if isinstance(value, int) and not isinstance(value, bool):
        return repr(value)
    if not hasattr(lab, "Pair"):
        return "something"
    try:
        empty = lab.evaluate(lab.parse(["(", ")"]))
    except SchemeError:  # there is no empty list yet
        empty = object()
    parts, link = [], value
    while isinstance(link, lab.Pair):
        parts.append(describe(lab, link.car))
        link = link.cdr
    ends = isinstance(link, type(empty)) and link == empty
    if not parts and not ends:
        return "something"
    return f"({' '.join(parts)}{'' if ends else ' . ' + describe(lab, link)})"


def read(name):
    """Return the (expression, result) pairs in a file."""
    with open(os.path.join(FOLDER, name + ".scm"), encoding="utf-8") as file:
        lines = [line.rstrip("\n") for line in file if line.strip()]
    return [tuple(part.strip() for part in line.rsplit("; =>", 1)) for line in lines]


def run(lab, name, frame):
    """Evaluate the expressions in a file, checking one at every step."""
    done = []
    for expression, want in read(name):
        before = "".join(f"in> {line}\n" for line in done[-12:])
        shown = expression if len(expression) < 400 else expression[:400] + "…"
        place = f"In {FOLDER}/{name}.scm, after these lines:\n{before}\n" if done else f"In {FOLDER}/{name}.scm:\n"
        call = f"{place}in> {shown}\n\n"
        try:
            got = describe(lab, lab.evaluate(lab.parse(lab.tokenize(expression)), frame))
        except SchemeError as error:
            got = type(error).__name__
            if got != want:
                raise Failed(f"{call}raised {got}: {error}\nbut the result should be {want}") from error
        except Failed:
            raise
        except Exception as error:
            raise Failed(f"{call}The result should be {want}, but:\n{explain_error(error, 'lab.py')}") from error
        if got != want:
            verb = "should raise" if want.endswith("Error") else "should be"
            raise Failed(f"{call}The result is {got}\nbut it {verb} {want}")
        done.append(shown)
        yield


def play(lab, *names, frame=None):
    """
    Check the results of all expressions in some files. Each file has a frame
    of its own. If there are more files, they take turns, line by line.
    """
    no_eval(lab)
    running = [run(lab, name, frame or lab.make_initial_frame()) for name in names]
    while running:
        running = [session for session in running if next(session, session) is not session]
