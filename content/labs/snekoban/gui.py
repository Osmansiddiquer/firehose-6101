"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import json
import os

STATE = {}


def respond(lab, request):
    moves = None
    if "names" in request:
        groups = ["tiny", "small", "medium", "large"]
        return sorted((name[:-5] for name in os.listdir("puzzles")), key=lambda name: (groups.index(name.split("_")[0]), name))
    if "raw" in request:
        with open(f"puzzles/{request['raw']}.json", encoding="utf-8") as file:
            return json.load(file)
    if "board" in request:
        STATE["game"], STATE["earlier"] = lab.make_new_game(request["board"]), []
    if "undo" in request and STATE["earlier"]:
        STATE["game"] = STATE["earlier"].pop()
    if "move" in request:
        STATE["earlier"].append(STATE["game"])
        STATE["game"] = lab.step_game(STATE["game"], request["move"])
    if "solve" in request:
        moves = lab.solve_puzzle(STATE["game"])
    return {
        "board": lab.dump_game(STATE["game"]),
        "won": bool(lab.victory_check(STATE["game"])),
        "solved": "solve" in request,
        "moves": moves,
    }
