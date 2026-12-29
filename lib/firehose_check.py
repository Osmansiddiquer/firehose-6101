#!/usr/bin/env python3
"""Run official lab tests on your computer; export a portable Firehose progress report.

Place this file in an extracted MIT lab folder containing test.py.
Install the dependencies specified by the official lab, then run:
    python firehose_check.py --lab image_processing --profile
The script runs the official pytest suite in your local Python environment.
Review the JSON before uploading: it contains outcomes and function names, not source code.
"""
import argparse
import cProfile
import hashlib
import json
import math
import os
import pstats
import sys
from pathlib import Path
from time import perf_counter

class Results:
    def __init__(self, ratio, digest):
        self.ratio, self.digest = ratio, digest
        self.collected = 0
        self.selected = 0
        self.tests = {}
        self.collection_errors = 0
        self.deselected = 0
    def pytest_collection_modifyitems(self, config, items):
        self.collected = len(items)
        self.selected = math.ceil(self.collected * self.ratio)
        selected = set(item.nodeid for item in sorted(items, key=lambda it: hashlib.sha256((self.digest+""+it.nodeid).encode()).digest())[:self.selected])
        remaining = [it for it in items if it.nodeid not in selected]
        if remaining:
            config.hook.pytest_deselected(items=remaining)
            items[:] = [it for it in items if it.nodeid in selected]
    def pytest_deselected(self, items):
        self.deselected += len(items)
    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors += 1
    def pytest_runtest_logreport(self, report):
        if report.when == "call" or (report.when in ("setup","teardown") and not report.passed):
            outcome = "xfailed" if report.skipped and hasattr(report,"wasxfail") else report.outcome
            if report.when != "call" and report.failed:
                outcome = "error"
            name = report.nodeid[:260]
            self.tests[name] = {
                "name": name, "outcome": outcome,
                "ms": round(max(0,report.duration)*1000,3),
            }
    def pytest_configure(self, config):
        # Keep the report independent of pytest behavior that would rerun or parallelize tests.
        self.tests.clear()

def main():
    p = argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--lab",required=True,help="Firehose lab ID printed on the lab page")
    p.add_argument("--local-ratio", type=float, default=1.0, help="Fraction of collected public pytest cases to run locally (0–1)")
    p.add_argument("--efficiency", action="store_true", help="Run enabled machine-neutral efficiency rules after local correctness passes")
    p.add_argument("--profile",action="store_true",help="collect function-level timing for code in this folder")
    p.add_argument("--output", type=Path, default=Path("firehose-report.json"))
    args = p.parse_args()
    if not 0 <= args.local_ratio <= 1: p.error("--local-ratio must be between 0 and 1")
    if not Path("test.py").is_file():
        p.error("run this inside the extracted lab folder containing test.py")
    try:
        import pytest
    except ImportError:
        p.error("pytest is not installed. Run: python -m pip install pytest")
    os.environ["PYTEST_DISABLE_PLUGIN_AUTOLOAD"]="1"
    os.environ.pop("PYTEST_ADDOPTS",None)
    sys.path.insert(0,str(Path.cwd()))
    test_digest = hashlib.sha256(Path("test.py").read_bytes()).hexdigest()
    results = Results(args.local_ratio, test_digest)
    profiler = cProfile.Profile() if args.profile else None
    started = perf_counter()
    if profiler:
        profiler.enable()
    try:
        exit_code = int(pytest.main(["-q","-o","addopts=","-p","no:cacheprovider","test.py"], plugins=[results]))
    finally:
        if profiler:
            profiler.disable()
    elapsed = max(0,perf_counter()-started)
    profile = []
    if profiler:
        cwd = Path.cwd()
        for (filename,line,name),(primitive,count,self_time,total_time,_) in pstats.Stats(profiler).stats.items():
            path = Path(filename)
            if not path.is_absolute() or not path.is_relative_to(cwd):
                continue
            path = path.relative_to(cwd)
            if (path.name in ("test.py","conftest.py",Path(__file__).name) or
                any(part.startswith(".") or part in ("venv","site-packages","__pycache__") for part in path.parts)):
                continue
            profile.append({"file":path.as_posix()[:120],"line":line,"name":name[:120],"calls":count,
                            "self_ms":round(self_time*1000,3),"total_ms":round(total_time*1000,3)})
        profile.sort(key=lambda row:row["self_ms"],reverse=True)
    counts = {s:sum(1 for r in results.tests.values() if r["outcome"]==s)
              for s in ("passed","failed","skipped","xfailed","error")}
    gate = results.collection_errors == 0 and results.collected > 0 and (
        (results.selected == 0 and exit_code == 5) or
        (exit_code == 0 and counts["passed"] == results.selected))
    efficiency = []
    if gate and args.efficiency and results.selected > 0:
        from firehose_efficiency import evaluate_efficiency
        efficiency = evaluate_efficiency(args.lab)
        gate = gate and all(x["status"] != "fail" for x in efficiency)
    report = {"version":1,"lab":args.lab,"python": ".".join(map(str,sys.version_info[:3])),
              "suite_sha256":test_digest,"exit_code":exit_code,"deselected":results.deselected,
              "collection_errors":results.collection_errors,"duration_ms":round(elapsed*1000,3),
              "counts":counts,"tests":list(results.tests.values())[:200],"profile":profile[:35],
              "split":{"ratio":args.local_ratio,"collected":results.collected,"selected":results.selected,
                       "remaining":results.collected-results.selected,"local_gate":gate,
                       "remote_status":("pending_configuration" if gate else "blocked_by_local")
                                       if results.collected>results.selected else "not_needed"},
              "efficiency":efficiency}
    args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(f"\nFirehose report written to {args.output}. Upload it from your Firehose lab page.")
    return 0 if gate else 1

if __name__ == "__main__":
    raise SystemExit(main())
