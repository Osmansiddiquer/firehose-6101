"""
Tools for the LISP Interpreter labs. You do not need to edit this file.

It has a function that recognizes numbers, the exceptions that your
interpreter raises, and a REPL to try your interpreter with.
"""
import sys
import traceback

try:
    import readline
except ImportError:  # not available on every computer
    readline = None


def number_or_symbol(value):
    """
    Convert a string to an integer or a float if that is possible. If it is
    not, return the string itself.

    >>> number_or_symbol("12")
    12
    >>> number_or_symbol("-0.75")
    -0.75
    >>> number_or_symbol("4.5.6")
    '4.5.6'
    >>> number_or_symbol("total")
    'total'
    """
    for kind in (int, float):
        try:
            return kind(value)
        except ValueError:
            pass
    return value


class SchemeError(Exception):
    """
    Something is wrong with a Scheme program. Do not raise this one directly.
    Raise one of its subclasses instead.
    """


class SchemeSyntaxError(SchemeError):
    """An expression is not written correctly."""


class SchemeNameError(SchemeError):
    """A name was looked up, but it has not been defined."""


class SchemeEvaluationError(SchemeError):
    """Something else went wrong while an expression was evaluated."""


class SchemeREPL:
    """
    Reads a line of Scheme, evaluates it, prints the result, and starts again.

    lab_module: the module with tokenize, parse and evaluate
    verbose: whether to show the tokens and the parsed expression, too
    repl_frame: the frame in which everything is evaluated, or None if
        evaluate does not have frames yet
    """

    KEYWORDS = (
        "define lambda if and or del let set! equal? < <= > >= + - * / #t #f "
        "not cons car cdr list list? list-ref length append begin"
    ).split()

    def __init__(self, lab_module, verbose=True, repl_frame=None):
        self.module = lab_module
        self.verbose = verbose
        self.frame = repl_frame

    def answer(self, line):
        """Evaluate one line, and return the text that should be printed."""
        shown = []
        try:
            tokens = self.module.tokenize(line)
            if self.verbose:
                shown.append(f"tokens> {tokens}")
            expression = self.module.parse(tokens)
            if self.verbose:
                shown.append(f"expression> {expression}")
            frames = [] if self.frame is None else [self.frame]
            shown.append(f"  out> {self.module.evaluate(expression, *frames)}")
        except SchemeError as error:
            if self.verbose:
                shown.append("".join(traceback.format_exception(error)).rstrip())
            shown.append(f"  EXCEPTION!! {type(error).__name__}: {error}")
        return "\n".join(shown)

    def complete(self, text, state):
        """Return a name that begins with the text. The Tab key uses this."""
        names = set(self.KEYWORDS)
        if hasattr(self.frame, "__iter__"):
            names.update(self.frame)
        fitting = sorted(name for name in names if name.startswith(text))
        return fitting[state] if state < len(fitting) else None

    def cmdloop(self):
        """Read and evaluate lines until the user types QUIT."""
        if readline and sys.stdin.isatty():
            readline.set_completer(self.complete)
            readline.set_completer_delims(" ()")
            readline.parse_and_bind("tab: complete")
        print("Welcome to your Scheme interpreter! Type QUIT to stop.")
        while True:
            try:
                line = input("in> ").strip()
            except KeyboardInterrupt:
                print()
                continue
            except (EOFError, OSError):  # there is nothing more to read
                line = "QUIT"
                print()
            if line.upper() == "QUIT":
                print("Goodbye!")
                return
            if line:
                try:
                    print(self.answer(line))
                except KeyboardInterrupt:
                    print("\nStopped.")
