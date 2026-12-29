"""Un archivo que falla dentro de un zip no puede dejar sin tapar a los demás."""
import io
import zipfile

import pytest

from anonimizar.ejecucion import tarea
from anonimizar.documentos.proceso import Result
from anonimizar.comun import archives


def zipped(**files):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        for name, data in files.items():
            book.writestr(name, data)
    return out.getvalue()


def convert(name, data, ai):
    if name == "malo":
        raise ValueError("dañado")
    return Result(b"tapado", "libre", [1])


def test_a_member_that_fails_is_listed_and_the_rest_are_covered():
    task = {"members": ["malo", "bueno"], "name": "a.zip"}
    new, detail, review = tarea._build(task, zipped(malo=b"m", bueno=b"b"), None, convert)
    with zipfile.ZipFile(io.BytesIO(new)) as book:
        assert book.read("bueno") == b"tapado" and book.read("malo") == b"m"
    assert review == ["malo: SIN TAPAR (ValueError: dañado)"]


def test_a_cv_heavier_than_thirty_megas_is_also_read(monkeypatch):
    monkeypatch.setattr(archives, "MAX_BYTES", 3)
    task = {"members": ["bueno"], "name": "a.zip"}
    new, _, review = tarea._build(task, zipped(bueno=b"12345"), None, convert)
    assert new and not review


def test_a_zip_where_every_member_failed_is_an_error_to_retry():
    with pytest.raises(ValueError, match="dañado"):
        tarea._build({"members": ["malo"], "name": "a.zip"}, zipped(malo=b"m"), None, convert)
