"""Checks each lab's starter files and tests: python3 test/labs_test.py [lab ...]

Reference solutions are kept out of this public repository. To check them too,
set LAB_SOLUTIONS to a folder with files named <lab>.py, and optionally
<lab>.wrong.json, and a folder <lab> with other files that students write. The first is a list of [text to replace, new text, words expected in a
failure message, words that pick the tests to run (optional)].
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "content"
LABS = sorted(p.parent for p in (ROOT / "labs").glob("*/cases.py"))
SOLUTIONS = os.environ.get("LAB_SOLUTIONS")


def run(lab, source=None, words=""):
    """Run a lab's tests the way a student would, and return the output."""
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / "lab"
        shutil.copytree(lab, work)
        for tool in ("labs.py", "labkit.py", "meter.py", "test.py"):
            shutil.copy(ROOT / "grader" / tool, work)
        if source is not None:
            (work / "lab.py").write_text(source)
            if Path(SOLUTIONS, lab.name).is_dir():
                shutil.copytree(Path(SOLUTIONS, lab.name), work, dirs_exist_ok=True)
        try:
            done = subprocess.run([sys.executable, "test.py", *words.split()], cwd=work, capture_output=True, text=True, timeout=60)
        except subprocess.TimeoutExpired:
            return "TIMEOUT"
        return done.stdout + done.stderr


def check_starter(lab):
    out = run(lab)
    count = len(re.findall(r'^@test\("[^"]+", "[^"]+"', (lab / "cases.py").read_text(), re.M))
    assert f"of {count} tests passed" in out, out[-1500:]
    assert "Traceback" not in out, out[-1500:]
    failed = len(re.findall("^FAIL", out, re.M))
    assert failed >= count * 0.7, f"only {failed} of {count} tests fail on the starter file"


def check_pytest(lab):
    """pytest finds exactly the tests in cases.py, and -k part1 picks some of them."""
    count = len(re.findall(r'^@test\("', (lab / "cases.py").read_text(), re.M))
    first = len(re.findall(r'^@test\("' + re.escape(re.search(r'^@test\("([^"]+)"', (lab / "cases.py").read_text(), re.M)[1]) + '"', (lab / "cases.py").read_text(), re.M))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / "lab"
        shutil.copytree(lab, work)
        for tool in ("labs.py", "labkit.py", "meter.py", "test.py"):
            shutil.copy(ROOT / "grader" / tool, work)
        for words, want in (([], count), (["-k", "part1"], first)):
            done = subprocess.run([sys.executable, "-m", "pytest", "-q", *words, "test.py"], cwd=work, capture_output=True, text=True, timeout=60)
            last = done.stdout.strip().splitlines()[-1]
            assert "error" not in last, last
            found = sum(int(n) for n in re.findall(r"(\d+) (?:passed|failed)", last))
            assert found == want, f"pytest {' '.join(words)} ran {found} tests instead of {want}: {last}"


def check_solution(lab, source):
    out = run(lab, source)
    assert re.search(r"^(\d+) of \1 tests passed", out, re.M), "\n".join(re.findall(r"^FAIL.*(?:\n .*)*", out, re.M))[:3000] or out[-1500:]


def check_wrong(lab, source, old, new, expected, words=""):
    assert old in source, "the text to replace is not in the solution"
    out = run(lab, source.replace(old, new), words)
    assert "FAIL" in out and expected in out, out[-1500:]


def main():
    chosen = [lab for lab in LABS if not sys.argv[1:] or lab.name in sys.argv[1:]]
    jobs = [(f"{lab.name}: starter", check_starter, lab) for lab in chosen]
    jobs += [(f"{lab.name}: pytest", check_pytest, lab) for lab in chosen]
    for lab in chosen if SOLUTIONS else []:
        source = Path(SOLUTIONS, lab.name + ".py").read_text()
        jobs.append((f"{lab.name}: solution", check_solution, lab, source))
        wrong = Path(SOLUTIONS, lab.name + ".wrong.json")
        for case in json.loads(wrong.read_text()) if wrong.exists() else []:
            jobs.append((f"{lab.name}: mistake {case[1][:60]!r}", check_wrong, lab, source, *case))

    def attempt(job):
        name, func, *args = job
        began = time.perf_counter()
        try:
            func(*args)
            return name, "", time.perf_counter() - began
        except AssertionError as err:
            return name, str(err) or "failed", 0

    failures = 0
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        for name, problem, seconds in pool.map(attempt, jobs):
            if problem:
                failures += 1
                print("FAIL", name, "\n    " + problem.replace("\n", "\n    "))
            elif seconds > 15:
                print(f"slow: {name} took {seconds:.0f} s")
    print(f"{len(jobs) - failures} of {len(jobs)} checks passed.")
    sys.exit(failures > 0)


if __name__ == "__main__":
    main()
