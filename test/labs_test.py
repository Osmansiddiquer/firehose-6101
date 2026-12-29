"""Checks each lab's starter files and tests: python3 test/labs_test.py

Reference solutions are kept out of this public repository. To check them too,
set LAB_SOLUTIONS to a folder with files named <lab>.py, and optionally
<lab>.wrong.json: a list of [text to replace, new text, words expected in a
failure message].
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "content"
LABS = sorted(p.parent for p in (ROOT / "labs").glob("*/cases.py"))
SOLUTIONS = os.environ.get("LAB_SOLUTIONS")


def run(lab, source=None):
    """Run a lab's tests the way a student would, and return the output."""
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / "lab"
        shutil.copytree(lab, work)
        for tool in ("labs.py", "labkit.py", "meter.py", "test.py"):
            shutil.copy(ROOT / "grader" / tool, work)
        if source is not None:
            (work / "lab.py").write_text(source)
        done = subprocess.run([sys.executable, "test.py"], cwd=work, capture_output=True, text=True, timeout=120)
        return done.stdout + done.stderr


class Labs(unittest.TestCase):
    def test_starters(self):
        for lab in LABS:
            with self.subTest(lab.name):
                out = run(lab)
                count = len(re.findall(r'^@test\("[^"]+", "[^"]+"', (lab / "cases.py").read_text(), re.M))
                self.assertIn(f"of {count} tests passed", out)
                self.assertNotIn("Traceback", out)
                self.assertGreaterEqual(out.count("\nFAIL") + out.startswith("FAIL"), count * 0.7)

    @unittest.skipUnless(SOLUTIONS, "LAB_SOLUTIONS is not set")
    def test_solutions(self):
        for lab in LABS:
            source = Path(SOLUTIONS, lab.name + ".py").read_text()
            with self.subTest(lab.name):
                self.assertNotIn("FAIL", run(lab, source))
            wrong = Path(SOLUTIONS, lab.name + ".wrong.json")
            cases = json.loads(wrong.read_text()) if wrong.exists() else []

            def attempt(case):
                old, new, words = case
                assert source.count(old) >= 1, old
                return case, run(lab, source.replace(old, new))

            with ThreadPoolExecutor(os.cpu_count()) as pool:
                for case, out in pool.map(attempt, cases):
                    with self.subTest(lab.name, change=case[1]):
                        self.assertIn("FAIL", out)
                        self.assertIn(case[2], out)


if __name__ == "__main__":
    unittest.main()
