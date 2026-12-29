from anonimizar.ejecucion.bitacora import Log
from anonimizar.informe import write


def test_the_report_is_written_in_a_fresh_clone_without_the_output_folder(tmp_path):
    out = tmp_path / "salida" / "Informe.xlsx"
    write(Log(tmp_path / "datos"), out)
    assert out.exists()
