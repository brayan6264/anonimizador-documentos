"""Los pendientes se procesan en la carpeta donde de verdad está cada archivo."""
from anonimizar.pendientes import real_parent, select

TASK = {"id": "x", "name": "HV.pdf", "path": "A/HV.pdf", "members": None, "parent": "mala",
        "manual": "hay otro con el mismo nombre en la misma carpeta"}
FILES = {"mala": [], "buena": [{"Name": "HV.pdf", "ID": "x"}]}


def test_the_parent_is_the_twin_folder_that_holds_the_file():
    assert real_parent(TASK, {"A": ["mala", "buena"]}, FILES.get) == "buena"


def test_twins_left_by_hand_are_retried_with_their_real_parent():
    state = {"x": {"estado": "manual", "detalle": TASK["manual"]}}
    [task] = select("gemelas", state, {"x": TASK}, lambda task: "buena")
    assert task["parent"] == "buena" and "manual" not in task


def test_new_files_are_those_the_log_does_not_know():
    assert [t["id"] for t in select("nuevas", {}, {"x": TASK}, lambda t: "buena")] == ["x"]
    assert not list(select("nuevas", {"x": {}}, {"x": TASK}, lambda t: "buena"))
