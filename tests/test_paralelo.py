"""Los archivos de un comprimido se procesan a la vez, con el mismo resultado."""
import os

from anonimizar.ejecucion import tarea
from anonimizar.documentos.proceso import Result
from tests.test_zip_tolerante import zipped


def convert(name, data, ai):
    if name == "malo":
        raise ValueError("dañado")
    return Result(data.upper() + str(os.getpid()).encode(), "libre", [1])


def test_members_run_in_other_processes_and_keep_their_order(monkeypatch, capsys):
    monkeypatch.setenv("MIEMBROS", "3")
    task = {"members": ["uno", "malo", "dos"], "name": "a.zip"}
    new, detail, review = tarea._build(task, zipped(uno=b"a", malo=b"m", dos=b"b"), None, convert)
    assert detail == "dentro del zip: uno, dos"
    assert review == ["malo: SIN TAPAR (ValueError: dañado)"]
    assert f"A{os.getpid()}".encode() not in new
    assert "a.zip: 3/3" in capsys.readouterr().out
