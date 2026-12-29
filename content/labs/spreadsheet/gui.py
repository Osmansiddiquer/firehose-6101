"""Connects the page in gui.js to lab.py. You do not need to edit this file."""
STATE = {}


def respond(lab, request):
    if STATE.get("lab") is not lab:  # lab.py has changed, so begin with a new spreadsheet
        STATE.update(lab=lab, sheet=lab.Spreadsheet())
        for name, formula in request["cells"].items():
            STATE["sheet"][name] = formula
    sheet = STATE["sheet"]
    if request.get("formula"):
        sheet[request["name"]] = request["formula"]
    elif request.get("name") and request["name"] in sheet:
        del sheet[request["name"]]
    return {f"{column}{row}": repr(cell.value) for (column, row), cell in sheet.cells.items()}
