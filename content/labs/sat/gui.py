"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import json
import os


def respond(lab, request):
    if "names" in request:
        problems = {}
        for name in sorted(os.listdir("schedules")):
            with open(f"schedules/{name}", encoding="utf-8") as file:
                problems[name[:-5].replace("_", " ")] = json.load(file)
        return problems
    students = {name: set(rooms) for name, rooms in request["students"].items()}
    formula = lab.boolify_scheduling_problem(students, request["rooms"])
    found = lab.satisfying_assignment(formula)
    return {"clauses": len(formula), "found": found and [name.split("_") for name, value in found.items() if value], "possible": found is not None}
