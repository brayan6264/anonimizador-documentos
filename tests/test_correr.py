import hashlib

import pytest

from anonimizar.ejecucion.bitacora import Log
from anonimizar.documentos.formatos import Result
from anonimizar.restaurar import restore
from anonimizar.almacen.seleccion import archives, tasks
from anonimizar.ejecucion.tarea import run


def md5(data):
    return hashlib.md5(data).hexdigest()


class FakeDrive:
    """Una carpeta «P» con un archivo ajeno: se puede copiar y reescribir, no mover."""

    def __init__(self, fail_write=False):
        self.folder, self.backup = {"HV.pdf": ("old", b"secret")}, {}
        self.fail_write = fail_write

    def read(self, file_id):
        return next(d for i, d in self.folder.values() if i == file_id)

    def md5(self, parent, name, file_id):
        assert self.folder[name][0] == file_id
        return md5(self.folder[name][1])

    def back_up(self, file_id, path, digest):
        saved = self.backup.setdefault("copia", self.read(file_id))
        if md5(saved) != digest:
            raise RuntimeError("en el respaldo hay otro")
        return "copia"

    def overwrite(self, local, parent, name):
        if self.fail_write:
            raise RuntimeError("sin permiso")
        self.folder[name] = (self.folder[name][0], local.read_bytes())

    def restore(self, copy, parent, name):
        self.folder[name] = (self.folder[name][0], self.backup[copy])


TASK = {"id": "old", "name": "HV.pdf", "path": "Dep/HV.pdf", "parent": "P", "members": None}


def clean(name, data, ai):
    return Result(b"clean", "libre", [1])


def test_the_original_is_copied_to_backup_and_the_same_file_is_rewritten(tmp_path):
    drive, log = FakeDrive(), Log(tmp_path)
    run(TASK, drive, None, log, convert=clean)
    assert drive.folder == {"HV.pdf": ("old", b"clean")}
    assert drive.backup == {"copia": b"secret"}
    record = log.state()["old"]
    assert record["estado"] == "hecho" and record["respaldo"] == "copia"
    assert record["md5_original"] == md5(b"secret") and record["md5_nuevo"] == md5(b"clean")


def test_if_writing_fails_the_original_is_intact_and_a_later_run_finishes(tmp_path):
    drive, log = FakeDrive(fail_write=True), Log(tmp_path)
    run(TASK, drive, None, log, convert=clean)
    assert drive.folder == {"HV.pdf": ("old", b"secret")}
    assert log.state()["old"]["estado"] == "por_mover"
    assert "sin permiso" in log.state()["old"]["detalle"]
    drive.fail_write = False
    run(TASK, drive, None, log, convert=pytest.fail)
    assert drive.folder == {"HV.pdf": ("old", b"clean")}
    assert "sin permiso" not in log.state()["old"]["detalle"]


def test_a_run_cut_after_writing_keeps_the_original_backup(tmp_path):
    drive, log = FakeDrive(), Log(tmp_path)
    run(TASK, drive, None, log, convert=clean)
    log.local("old", "HV.pdf").write_bytes(b"clean")
    log.write("old", estado="por_mover")
    run(TASK, drive, None, log, convert=pytest.fail)
    assert drive.backup == {"copia": b"secret"}
    assert log.state()["old"]["estado"] == "hecho"


def test_nothing_is_touched_when_there_is_nothing_to_hide_or_when_simulating(tmp_path):
    for convert, dry in ((lambda *a: Result(None, "no es hoja de vida"), False), (clean, True)):
        drive = FakeDrive()
        run(TASK, drive, None, Log(tmp_path / str(dry)), convert=convert, dry=dry)
        assert drive.folder == {"HV.pdf": ("old", b"secret")} and not drive.backup


def test_restoring_puts_the_original_content_back_in_the_same_file(tmp_path):
    drive, log = FakeDrive(), Log(tmp_path)
    run(TASK, drive, None, log, convert=clean)
    restore(log.state()["old"], drive, log)
    assert drive.folder == {"HV.pdf": ("old", b"secret")}
    assert log.state()["old"]["estado"] == "restaurado"


def test_a_file_edited_after_anonymizing_is_not_restored_over(tmp_path):
    drive, log = FakeDrive(), Log(tmp_path)
    run(TASK, drive, None, log, convert=clean)
    drive.folder["HV.pdf"] = ("old", b"edited")
    with pytest.raises(RuntimeError):
        restore(log.state()["old"], drive, log)
    assert drive.folder == {"HV.pdf": ("old", b"edited")}


def test_only_files_named_as_a_cv_are_selected_and_twins_are_left_for_a_person():
    listing = [{"Path": "Dep", "Name": "Dep", "ID": "D", "IsDir": True}] + [
        {"Path": f"Dep/{n}", "Name": n, "ID": i, "IsDir": False} for n, i in
        (("249_HV_Sigep.pdf", "1"), ("Contrato.pdf", "2"), ("CV.pdf", "3"), ("CV.pdf", "4"),
         ("soportes.zip", "5"), ("anexos.rar", "6"))]
    found = tasks(listing, {"5": ["a/Hoja de vida.pdf", "a/cedula.pdf"], "6": ["HV.pdf"]})
    by_id = {t["id"]: t for t in found}
    assert set(by_id) == {"1", "3", "4", "5", "6"}
    assert by_id["1"]["parent"] == "D" and not by_id["1"].get("manual")
    assert by_id["3"]["manual"] and by_id["4"]["manual"] and by_id["6"]["manual"]
    assert by_id["5"]["members"] == ["a/Hoja de vida.pdf"]


def test_an_archive_that_cannot_be_opened_is_reported():
    listing = [{"Path": "soportes.zip", "Name": "soportes.zip", "ID": "9", "IsDir": False}]
    assert tasks(listing, {})[0]["manual"].startswith("no se pudo abrir")


def test_huge_archives_are_not_downloaded():
    listing = [{"Name": n, "ID": n, "IsDir": False, "Size": s} for n, s in
               (("chico.zip", 10), ("enorme.zip", 8 * 10**9), ("a.pdf", 5))]
    assert [z["id"] for z in archives(listing)] == ["chico.zip"]
