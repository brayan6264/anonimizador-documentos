"""Anonimiza las hojas de vida o, con «--contratos», los contratos. «--simular» no toca Drive; «--limite N» procesa solo N archivos."""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed

import fitz

from anonimizar.config import require
from anonimizar.ejecucion.avance import remaining
from anonimizar.ejecucion.bitacora import Log
from anonimizar.informe import write
from anonimizar.almacen.nube import Drive
from anonimizar.ejecucion.tarea import DONE, run
from anonimizar.ejecucion.trabajos import CONTRACTS, CVS
from anonimizar.lectura.words import _binary


STOP_AFTER = 10


def work(task, remote, state, dry, job):
    fitz.TOOLS.mupdf_display_errors(False)
    ai, log = job.ai(), Log(state)
    run(task, Drive(remote, job.backup), ai, log, convert=job.convert, dry=dry)
    return log.state().get(task["id"], {}), ai.cost() if ai else 0


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--simular", action="store_true")
    args.add_argument("--contratos", action="store_true")
    args.add_argument("--limite", type=int)
    args.add_argument("--hilos", type=int, default=4)
    options = args.parse_args()
    remote = "gdrive" if options.simular else "gdrive_edicion"
    job = CONTRACTS if options.contratos else CVS
    state = job.state + ("-simulacro" if options.simular else "")
    require("DRIVE_RAIZ")
    backup = require("DRIVE_RESPALDO_CONTRATOS" if options.contratos else "DRIVE_RESPALDO_HV")
    if backup == require("DRIVE_RAIZ"):
        raise SystemExit("La carpeta de respaldo no puede ser la misma que la de origen")
    log = Log(state)
    if sys.platform == "darwin":
        _binary()  # se compila una vez, antes de repartir el trabajo
    finished = {i for i, r in log.state().items() if r["estado"] in DONE}
    if f"{remote}:" not in subprocess.run(["rclone", "listremotes"], capture_output=True,
                                          text=True).stdout.split():
        raise SystemExit("Falta autorizar Drive:  rclone config create gdrive_edicion "
                         "drive scope drive")
    pending = [t for t in job.plan(Drive(remote)) if t["id"] not in finished]
    pending = pending[:options.limite]
    print(f"Por procesar: {len(pending)} archivos", flush=True)
    spent, failures, start = 0.0, 0, time.time()
    try:
        with ProcessPoolExecutor(options.hilos) as pool:
            queued = [pool.submit(work, t, remote, state, options.simular, job) for t in pending]
            for number, done in enumerate(as_completed(queued), start=1):
                record, cost = done.result()
                spent += cost
                print(f"{number}/{len(queued)} {record.get('estado')}: {record.get('name')}"
                      f"  (IA ${spent:.2f}; {remaining(start, number, len(queued))})", flush=True)
                failures = failures + 1 if record.get("estado") in ("error", "por_mover") else 0
                if failures >= STOP_AFTER:
                    print(f"{STOP_AFTER} fallos seguidos: me detengo. Último: "
                          f"{record.get('detalle')}")
                    pool.shutdown(cancel_futures=True)
                    break
    finally:
        out = f"{job.report}{' (simulacro)' if options.simular else ''}.xlsx"
        print("Informe:", write(log, out))


if __name__ == "__main__":
    main()
