"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import os

from scheme_utils import SchemeREPL

STATE = {}


def respond(lab, request):
    note = ""
    if STATE.get("lab") is not lab or request.get("fresh"):  # lab.py has changed: begin again
        if "lab" in STATE and STATE["lab"] is not lab:
            note = "lab.py has changed, so this is a new session.\n"
        frame = lab.make_initial_frame() if hasattr(lab, "make_initial_frame") else None
        STATE.update(lab=lab, repl=SchemeREPL(lab, repl_frame=frame))
        for name in request.get("files", []):
            lab.evaluate_file(os.path.join("test_files", name), frame)
    STATE["repl"].verbose = request.get("verbose", False)
    return note + (STATE["repl"].answer(request["line"]) if request.get("line") else "")
