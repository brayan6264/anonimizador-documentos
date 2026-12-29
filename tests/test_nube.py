import json

import pytest

from anonimizar.almacen import nube


def test_the_listing_is_read_dependency_by_dependency_with_full_paths(monkeypatch):
    def entry(path, folder, ident):
        return {"Path": path, "Name": path.rsplit("/", 1)[-1], "IsDir": folder, "ID": ident}

    answers = {nube.ROOT: [entry("Admin", True, "A")], "A": [entry("Artes", True, "B")],
               "B": [entry("x", True, "C"), entry("x/HV.pdf", False, "1")]}

    def fake(*args, **kwargs):
        assert "--fast-list" not in args  # desde la raíz omite carpetas enteras
        folder = args[-1].split("root_folder_id=")[1].split(":")[0]
        return json.dumps(answers[folder])

    monkeypatch.setattr(nube, "_rclone", fake)
    paths = {e["ID"]: e["Path"] for e in nube.Drive("gdrive").listing()}
    assert paths == {"A": "Admin", "B": "Admin/Artes", "C": "Admin/Artes/x",
                     "1": "Admin/Artes/x/HV.pdf"}


def drive_with(monkeypatch, backup, copied=None):
    """Un Drive cuyo respaldo trae «backup»; devuelve también lo que se le pidió."""
    calls = []

    def fake(*args, **kwargs):
        calls.append(args)
        if args[:2] == ("lsjson", "--stat"):  # el respaldo se consulta por nombre exacto
            if not backup:
                raise RuntimeError("rclone: error in ListJSON: object not found")
            return json.dumps(backup[0])
        if args[0] == "lsjson":
            return json.dumps(backup)
        backup.append({"Name": copied, "ID": "c", "Hashes": {"md5": "aaa"}})
        return ""

    monkeypatch.setattr(nube, "_rclone", fake)
    return nube.Drive("gdrive_edicion"), calls


def test_the_copy_goes_loose_in_backup_so_no_folder_is_ever_created(monkeypatch):
    drive, calls = drive_with(monkeypatch, [], copied="HV (1).pdf")
    assert drive.back_up("1", "Dep/HV.pdf", "aaa") == "c"
    [copy] = [call for call in calls if call[0] == "backend"]
    assert copy[-1] == f"gdrive_edicion,root_folder_id={nube.BACKUP}:HV (1).pdf"


def test_a_different_file_already_in_backup_is_never_overwritten(monkeypatch):
    drive, calls = drive_with(monkeypatch, [{"Name": "HV (1).pdf", "ID": "x", "Hashes": {"md5": "zzz"}}])
    with pytest.raises(RuntimeError):
        drive.back_up("1", "Dep/HV.pdf", "aaa")
    assert not any(call[0] == "backend" for call in calls)


def test_a_folder_that_now_holds_another_file_is_not_written(monkeypatch):
    drive, _ = drive_with(monkeypatch, [{"Name": "HV.pdf", "ID": "otro", "Hashes": {"md5": "a"}}])
    with pytest.raises(RuntimeError):
        drive.md5("P", "HV.pdf", "1")
