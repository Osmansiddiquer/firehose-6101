"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import sys

sys.setrecursionlimit(2_500)
STATE = {}


def respond(lab, request):
    message = ""
    if "new" in request:
        dimensions, mice, seed = request["new"]
        lab.random_coordinates.seed = seed
        flat = len(dimensions) == 2
        STATE["flat"] = flat
        STATE["game"] = lab.new_game_2d(*dimensions, mice) if flat else lab.new_game_nd(tuple(dimensions), mice)
    game, flat = STATE["game"], STATE["flat"]
    if "reveal" in request:
        place = tuple(request["reveal"])
        count = lab.reveal_2d(game, *place) if flat else lab.reveal_nd(game, place)
        message = f"reveal_{'2d' if flat else 'nd'} returned {count}"
    if "bed" in request:
        place = tuple(request["bed"])
        name = "toggle_bed_2d" if flat else "toggle_bed_nd"
        if not hasattr(lab, name):
            message = f"There is no function {name} in lab.py yet. That comes in section 5."
        else:
            on = getattr(lab, name)(game, *place) if flat else getattr(lab, name)(game, place)
            message = f"{name} returned {on}"
    everything = bool(request.get("all"))
    return {
        "board": lab.render_2d(game, everything) if flat else lab.render_nd(game, everything),
        "state": game["state"],
        "message": message,
    }
