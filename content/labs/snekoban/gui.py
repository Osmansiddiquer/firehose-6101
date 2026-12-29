"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import json
import os

STATE = {}


def respond(lab, request):
    moves = None
    if "names" in request:
        return sorted(name[:-5] for name in os.listdir("puzzles"))
    if "level" in request:
        with open(f"puzzles/{request['level']}.json", encoding="utf-8") as file:
            STATE["game"] = lab.make_new_game(json.load(file))
    if "board" in request:
        STATE["game"] = lab.make_new_game(request["board"])
    if "move" in request:
        STATE["game"] = lab.step_game(STATE["game"], request["move"])
    if "solve" in request:
        moves = lab.solve_puzzle(STATE["game"])
    return {
        "board": lab.dump_game(STATE["game"]),
        "won": bool(lab.victory_check(STATE["game"])),
        "solved": "solve" in request,
        "moves": moves,
    }
