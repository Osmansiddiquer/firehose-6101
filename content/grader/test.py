"""
Runs the tests for this lab. The tests themselves are in cases.py.

    pytest test.py              run every test
    pytest -k part1 test.py     run only the tests for Part 1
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

    @pytest.mark.parametrize("case", CASES, ids=[case["name"].replace("Part ", "part", 1) for case in CASES])
    def test_lab(case):
        outcome, message, output = labs.run_case(case)
        if output:
            print(output)
        if outcome != "passed":
            pytest.fail(message, pytrace=False)
