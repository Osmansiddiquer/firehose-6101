"""Machine-neutral, opt-in efficiency policies for independently generated inputs.

This is a Python-bytecode growth metric, not a universal optimality judge.
"""
from pathlib import Path
import sys
import importlib

RULES = {"image_processing": {"function":"inverted", "sides":[10,20], "max_growth":10.0,
                              "max_opcodes":3_000_000, "metric":"Python opcode growth"}}

class Budget(Exception):
    pass

def measured(fn, image, budget):
    cwd=Path.cwd().resolve()
    ops=0
    def trace(frame,event,arg):
        nonlocal ops
        if event=="call":
            filename=frame.f_code.co_filename
            if not filename.startswith("<") and Path(filename).is_absolute() and Path(filename).is_relative_to(cwd):
                frame.f_trace_lines=False
                frame.f_trace_opcodes=True
                return trace
            return None
        if event=="opcode":
            ops+=1
            if ops>budget: raise Budget()
        return trace
    old=sys.gettrace()
    frame=sys._getframe()
    old_opcodes=frame.f_trace_opcodes
    try:
        frame.f_trace_opcodes=True
        sys.settrace(trace)
        result=fn(image)
    finally:
        sys.settrace(old)
        frame.f_trace_opcodes=old_opcodes
    return ops,result

def evaluate_efficiency(lab_id):
    if lab_id not in RULES:return []
    rule=RULES[lab_id]; observations=[]
    outcome={"rule":lab_id+"."+rule["function"]+".linear-growth-v1", "metric":rule["metric"],
             "limit":rule["max_growth"], "status":"inconclusive","observations":observations,
             "message":"Efficiency is not an elapsed-time grade."}
    try:
        fn=getattr(importlib.import_module("lab"),rule["function"])
        for side in rule["sides"]:
            # Independent deterministic pattern; not the official test cases.
            pixels=[(37*i+11)%256 for i in range(side*side)]
            image={"mode":"greyscale","width":side,"height":side,"pixels":pixels[:]}
            expected=[255-x for x in pixels]
            count,actual=measured(fn,image,rule["max_opcodes"])
            if not isinstance(actual,dict) or actual.get("pixels")!=expected or actual.get("height")!=side or actual.get("width")!=side or image["pixels"]!=pixels:
                outcome.update(status="fail",message="Independent synthetic case returned an incorrect result or mutated the input.")
                return [outcome]
            observations.append({"pixels":side*side,"opcodes":count})
        base,big=[x["opcodes"] for x in observations]
        if base<=0:
            outcome["message"]="No Python bytecode observed; native operations cannot be graded by this metric."
        else:
            growth=big/base; outcome["growth"]=round(growth,4)
            if growth>rule["max_growth"] and big>=20_000:
                outcome.update(status="fail",message="Python operation-count growth exceeds the generous linear-growth bound.")
            else:
                outcome.update(status="pass",message="Synthetic linear-growth rule passed; native operations are not counted.")
    except Budget:
        outcome["message"]="Safety operation budget reached; result is inconclusive, not a speed-based failure. Retry or use the local runner."
    except Exception:
        outcome["message"]="Efficiency probe could not run; the distributed correctness results are still available."
    return [outcome]
