"""
Runs the tests for this lab. The tests themselves are in cases.py.

    pytest test.py              run every test
    pytest -k blurred test.py   run only tests with "blurred" in their name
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

    @pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
    def test_lab(case):
        outcome, message, output = labs.run_case(case)
        print(output)
        if outcome != "passed":
            pytest.fail(message, pytrace=False)
