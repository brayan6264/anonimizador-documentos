import pickle
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace

from anonimizar import correr
from anonimizar.almacen.nube import Drive
from anonimizar.ejecucion.trabajos import CONTRACTS, CVS, Job


def test_both_jobs_can_be_sent_to_another_process():
    for job in (CVS, CONTRACTS):
        assert pickle.loads(pickle.dumps(job)) == job


def test_a_whole_run_processes_the_plan_and_writes_its_own_report(monkeypatch, tmp_path):
    reports = []
    job = Job(str(tmp_path), "salida/x", lambda drive: [{"id": "1"}], None, None, "B")
    monkeypatch.setattr(correr, "CONTRACTS", job)
    monkeypatch.setattr(correr, "ProcessPoolExecutor", ThreadPoolExecutor)
    monkeypatch.setattr(correr, "work", lambda *a: ({"estado": "hecho", "name": "c.pdf"}, 0))
    monkeypatch.setattr(correr, "write", lambda log, out: reports.append(out))
    monkeypatch.setattr(correr, "_binary", lambda: None)
    monkeypatch.setattr(correr.subprocess, "run",
                        lambda *a, **k: SimpleNamespace(stdout="gdrive_edicion:"))
    monkeypatch.setattr("sys.argv", ["correr", "--contratos", "--hilos", "1"])
    correr.main()
    assert reports == ["salida/x.xlsx"]


def test_contract_originals_go_to_their_own_backup_folder():
    assert CONTRACTS.backup == "respaldo-contratos" != CVS.backup
    drive = Drive("gdrive_edicion", CONTRACTS.backup)
    assert CONTRACTS.backup in drive._at(drive.backup, "a.pdf")
