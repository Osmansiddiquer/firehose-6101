"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
import pickle

STATE = {"lab": None, "data": {}}


def load(name):
    with open(f"resources/{name}.pickle", "rb") as file:
        return pickle.load(file)


def respond(lab, request):
    raw = load(request["database"])
    ids = load("names")
    names = {number: name for name, number in ids.items()}
    if "names" in request:
        return sorted({names[actor] for record in raw for actor in record[:2]})
    if STATE["lab"] is not lab:
        STATE.update(lab=lab, data={})
    if request["database"] not in STATE["data"]:
        STATE["data"][request["database"]] = lab.transform_data(raw)
    data = STATE["data"][request["database"]]

    if "number" in request:
        found = lab.actors_with_bacon_number(data, request["number"])
        return {"people": sorted(names.get(actor, str(actor)) for actor in found)}
    for name in request["actors"]:
        if name not in ids:
            return {"unknown": name}
    actors = [ids[name] for name in request["actors"]]
    if request["ask"] == "together":
        return {"together": bool(lab.acted_together(data, *actors))}
    path = lab.bacon_path(data, actors[1]) if request["ask"] == "bacon" else lab.actor_to_actor_path(data, *actors)
    return {"path": path and [names.get(actor, str(actor)) for actor in path]}
