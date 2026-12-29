"""Runs a lab's tests. The same file is used on the site and on your computer.

Correctness tests use lab.py as written. Speed tests use a second copy that
counts steps (see meter.py), so they give the same result on every computer.
"""
import base64
import importlib
import io
import json
import os
import sys
import types
from contextlib import redirect_stdout

import labkit
from meter import Meter, compile_metered, explain_error, measure

EMIT = None  # set by the site: receives JSON text while tests run
TESTS = []
METER = Meter()
LOADED = {}  # the text of lab.py
RUNAWAY = 60_000_000


class Failed(Exception):
    """A test found a wrong answer. The message is written for the student."""


def test(part, title, speed=False):
    """Register a test. Speed tests receive the step-counting copy of lab.py."""
    def register(func):
        TESTS.append({"name": f"{part}: {title}", "part": part, "func": func, "speed": speed})
        return func
    return register


def short(value, limit=160):
    text = repr(value)
    return text if len(text) <= limit else text[:limit] + "…"


def expect(got, want, call):
    if type(got) is not type(want) and not (isinstance(got, (int, float)) and isinstance(want, (int, float))):
        raise Failed(f"{call} returned {short(got)}, which is a {type(got).__name__}. It should be a {type(want).__name__}: {short(want)}")
    if got != want:
        raise Failed(f"{call} returned {short(got)}\nbut it should be {short(want)}")


def steps(func, limit=RUNAWAY):
    """How many steps func() takes. Raises TooMuchWork past the limit."""
    return measure(METER, func, limit)[1]


def load(source, speed=False, name="lab"):
    """Run the student's file as a module and return it."""
    LOADED["source"] = source
    module = types.ModuleType(name)
    module.__file__ = "lab.py"
    if speed:
        module.__meter__ = METER
        code = compile_metered(source, "lab.py")
    else:
        code = compile(source, "lab.py", "exec")
    sys.modules[name] = module
    exec(code, module.__dict__)
    return module


def run_program(arguments, typed):
    """
    Run lab.py like "python3 lab.py argument ...", with some lines of text
    that are typed while it runs. Return what it prints.
    """
    old = sys.argv, sys.stdin, sys.modules["__main__"]
    out = io.StringIO()
    try:
        sys.argv, sys.stdin = ["lab.py", *arguments], io.StringIO(typed)
        with redirect_stdout(out):
            load(LOADED["source"], name="__main__")
    except SystemExit:
        pass
    finally:
        sys.argv, sys.stdin, sys.modules["__main__"] = old
    return out.getvalue()


def clip(text):
    return text if len(text) <= 4000 else text[:4000] + "\n... (output cut off)"


def attempt(func):
    """Call func() and return (outcome, message, printed output)."""
    out = io.StringIO()
    outcome, message = "passed", ""
    try:
        with redirect_stdout(out):
            func()
    except Failed as err:
        outcome, message = "failed", str(err)
    except BaseException as err:
        outcome, message = "failed", explain_error(err, "lab.py")
    return outcome, message, clip(out.getvalue())


def collect():
    """Return the lab's tests, which are registered when cases.py is loaded."""
    importlib.import_module("cases")
    return TESTS


def load_both(source):
    """Load lab.py twice: as written, and as a copy that counts steps."""
    return {False: load(source), True: load(source, speed=True)}


def run_case(case):
    """Run one test on the lab.py in this folder. Used by pytest."""
    def run():
        with open("lab.py", encoding="utf-8") as file:
            case["func"](load(file.read(), case["speed"]))
    return attempt(run)


CURRENT = {}


def use_gui(source, request, extra=None):
    """Answer one request from the lab's page (gui.js), using the student's code."""
    def answer():
        if CURRENT.get("code") != (source, extra):
            CURRENT.update(lab=load(source), code=(source, extra))
        CURRENT["view"] = importlib.import_module("gui").respond(CURRENT["lab"], request)
    CURRENT["view"] = None
    _, message, output = attempt(answer)
    return {"message": message, "output": output, "view": None if message else CURRENT["view"]}


def grade(source, names=None, only_run=False, gui=None, extra=None):
    """Yield one result at a time through EMIT and return a summary."""
    for name, text in (extra or {}).items():  # other files that the student writes
        os.makedirs(os.path.dirname(name) or ".", exist_ok=True)
        with open(name, "w", encoding="utf-8") as file:
            file.write(text)
    def emit(**value):
        if EMIT:
            EMIT(json.dumps(value))

    if gui is not None:
        return use_gui(source, gui, extra)
    if only_run:
        sys.stdin = io.StringIO()  # nobody can type here, so input() ends at once
        labkit.DISPLAY = lambda png, label: emit(picture=base64.b64encode(png).decode(), label=label)
        _, message, output = attempt(lambda: load(source, name="__main__"))
        return {"message": message, "output": output}

    labkit.DISPLAY = lambda png, label: None
    loaded = {}
    outcome, message, output = attempt(lambda: loaded.update(load_both(source)))
    if outcome != "passed":
        return {"message": "lab.py could not be loaded.\n" + message, "output": output, "tests": []}
    results = []
    for case in collect():
        if names is not None and case["name"] not in names:
            continue
        emit(starting=case["name"])
        outcome, message, output = attempt(lambda: case["func"](loaded[case["speed"]]))
        results.append({"name": case["name"], "part": case["part"], "outcome": outcome, "message": message, "output": output})
        emit(test=results[-1])
    return {"message": "", "output": "", "tests": results}


def main():
    """Command line: python3 test.py [words to match in test names]"""
    wanted = [w.lower() for w in sys.argv[1:]]
    names = [t["name"] for t in collect() if all(w in t["name"].lower() for w in wanted)]
    with open("lab.py", encoding="utf-8") as file:
        result = grade(file.read(), names)
    if result["message"]:
        print(result["message"])
        sys.exit(1)
    for case in result["tests"]:
        print("PASS" if case["outcome"] == "passed" else "FAIL", case["name"])
        for text in (case["message"], case["output"] and "Printed:\n" + case["output"]):
            if text and case["outcome"] != "passed":
                print("     " + text.rstrip().replace("\n", "\n     "))
    passed = sum(t["outcome"] == "passed" for t in result["tests"])
    print(f"\n{passed} of {len(result['tests'])} tests passed.")
    sys.exit(passed != len(result["tests"]))
