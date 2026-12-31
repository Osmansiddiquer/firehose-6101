"""
Runs the tests for this lab. The tests themselves are in cases.py.

    pytest test.py              run every test
    pytest -k part1 test.py     run only the tests for the first part
    pytest -x test.py           stop at the first test that fails
    python3 test.py             the same tests, without needing pytest
"""
import os
import sys

os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())

import labs

if __name__ == "__main__":
    labs.main()
else:
    import pytest

    CASES = labs.collect()
    PARTS = list(dict.fromkeys(case["part"] for case in CASES))

    def numbered_name(case):
        """Number the parts, as in "part2 Autocomplete: ...", so that -k part2 always works."""
        number = PARTS.index(case["part"]) + 1
        if case["part"] == f"Part {number}":
            return case["name"].replace("Part ", "part", 1)
        return f"part{number} {case['name']}"

    @pytest.mark.parametrize("case", CASES, ids=[numbered_name(case) for case in CASES])
    def test_lab(case):
        outcome, message, output = labs.run_case(case)
        if output:
            print(output)
        if outcome != "passed":
            pytest.fail(message, pytrace=False)
