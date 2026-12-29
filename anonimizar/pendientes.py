"""Lo que la corrida normal deja para después: «python -m anonimizar.pendientes CASO [N]».

gemelas: carpetas distintas con el mismo nombre; cada archivo se procesa en su carpeta real.
errores: se reintentan de a uno (sirve para lo que falló por memoria o conexión).
nuevas:  archivos subidos a Drive después de la primera lectura."""
import collections
import sys
from concurrent.futures import ProcessPoolExecutor

from anonimizar.almacen.nube import Drive
from anonimizar.correr import work
from anonimizar.ejecucion.bitacora import Log
from anonimizar.ejecucion.trabajos import CVS, listing_of
from anonimizar.informe import write

WORKERS = {"gemelas": 3, "errores": 1, "nuevas": 6}
REMOTE = "gdrive_edicion"


def real_parent(task, folders, files_in):
    """La única carpeta con ese nombre que tiene este archivo, y uno solo así llamado."""
    found = []
    for folder in folders[task["path"].rpartition("/")[0]]:
        named = [e for e in files_in(folder) if e["Name"] == task["name"]]
        if len(named) == 1 and named[0]["ID"] == task["id"]:
            found.append(folder)
    return found[0] if len(found) == 1 else None


def _wanted(kind, record):
    if kind == "gemelas":
        return record["estado"] == "manual" and "mismo nombre" in record.get("detalle", "")
    return record["estado"] == ("error" if kind == "errores" else "nueva")


def select(kind, state, plan, parent_of):
    """Las tareas de ese caso, cada una con la carpeta donde de verdad está."""
    if kind == "nuevas":
        state = {i: {"estado": "nueva"} for i in plan if i not in state}
    for ident, record in state.items():
        if ident not in plan or not _wanted(kind, record):
            continue
        task = {k: v for k, v in plan[ident].items() if k != "manual"}
        if task["members"] and not task["name"].lower().endswith(".zip"):
            continue  # un .rar o .7z no se puede volver a armar
        task["parent"] = record["parent"] if kind == "errores" else parent_of(task)
        if task["parent"] is None and "/" in task["path"]:
            print("se deja manual:", task["path"])
            continue
        yield task


def _plan(drive):
    plan = {task["id"]: task for task in CVS.plan(drive)}
    folders, cache = collections.defaultdict(list), {}
    for entry in listing_of(drive):
        if entry["IsDir"]:
            folders[entry["Path"]].append(entry["ID"])

    def files_in(folder):
        if folder not in cache:
            cache[folder] = drive.files(folder)
        return cache[folder]
    return plan, lambda task: real_parent(task, folders, files_in)


def main(kind, limit=None):
    if kind not in WORKERS:
        raise SystemExit(__doc__)
    drive, log = Drive(REMOTE), Log(CVS.state)
    plan, parent_of = _plan(drive)
    todo = list(select(kind, log.state(), plan, parent_of))[:limit]
    print(f"Por procesar: {len(todo)}", flush=True)
    for task in todo:
        log.write(task["id"], estado="repasar", revisar=[])
    counts = collections.Counter()
    args = [[value] * len(todo) for value in (REMOTE, CVS.state, False, CVS)]
    with ProcessPoolExecutor(WORKERS[kind]) as pool:
        for number, (record, _) in enumerate(pool.map(work, todo, *args), start=1):
            counts[record["estado"]] += 1
            print(f"{number}/{len(todo)} {record['estado']}: {record['name']}", flush=True)
    print(dict(counts))
    print("Informe:", write(log, f"{CVS.report}.xlsx"))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "", int(sys.argv[2]) if sys.argv[2:] else None)
