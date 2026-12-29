"""Un archivo de principio a fin: anonimizar, respaldar el original y reemplazarlo."""
import hashlib

from anonimizar.documentos.comprimido import rebuild
from anonimizar.documentos.formatos import process
from anonimizar.ejecucion.paralelo import results

DONE = ("hecho", "sin cambios", "simulado", "manual")


def _build(task, data, ai, convert):
    """(nuevo contenido o None, detalle, qué revisar)."""
    if not task["members"]:
        result = convert(task["name"], data, ai)
        return result.data, f"{result.kind}; páginas {result.pages}", result.left
    replaced, notes, review = {}, [], []
    done = results(task["name"], data, task["members"], ai, convert)
    for member, (result, failed) in zip(task["members"], done):
        short = member.rsplit("/", 1)[-1]
        if failed:
            review.append(f"{short}: SIN TAPAR ({failed})")
            continue
        if result.data:
            replaced[member] = result.data
            notes.append(short)
        review += [f"{short}: {p}" for p in result.left]
    if not replaced and any("SIN TAPAR" in note for note in review):
        raise ValueError("; ".join(review))  # nada se pudo leer: queda para reintentar
    new = rebuild(data, replaced) if replaced else None
    return new, "dentro del zip: " + ", ".join(notes), review


def _publish(task, local, drive, log, record):
    """Copia el original al respaldo y escribe el nuevo sobre el mismo archivo."""
    new = hashlib.md5(local.read_bytes()).hexdigest()
    log.write(task["id"], estado="por_mover", md5_nuevo=new, **record)
    where = task["parent"], task["name"]
    current = drive.md5(*where, task["id"])
    if current != new:  # si ya es el nuevo, se había escrito antes de cortarse
        copy = drive.back_up(task["id"], task["path"], current)
        log.write(task["id"], respaldo=copy, md5_original=current)
        drive.overwrite(local, *where)
        if drive.md5(*where, task["id"]) != new:
            raise RuntimeError("el archivo no quedó con el contenido nuevo")
    log.write(task["id"], estado="hecho",
              detalle=record.get("detalle", "terminado en un reintento"))
    local.unlink()


def run(task, drive, ai, log, convert=process, dry=False):
    before = log.state().get(task["id"], {})
    if before.get("estado") in DONE and not (before["estado"] == "simulado" and not dry):
        return
    record = {key: task[key] for key in ("name", "path", "parent")}
    local = log.local(task["id"], task["name"])
    try:
        if task.get("manual"):
            return log.write(task["id"], estado="manual", detalle=task["manual"], **record)
        if not (before.get("estado") == "por_mover" and local.exists()):
            new, detail, review = _build(task, drive.read(task["id"]), ai, convert)
            record.update(detalle=detail, revisar=[str(r) for r in review])
            if new is None:
                return log.write(task["id"], estado="sin cambios", **record)
            local.write_bytes(new)
        if dry:
            return log.write(task["id"], estado="simulado", **record)
        _publish(task, local, drive, log, record)
    except Exception as error:
        # Si se cortó al reemplazar, sigue pendiente para terminarlo después.
        moved = log.state().get(task["id"], {}).get("estado") == "por_mover"
        log.write(task["id"], estado="por_mover" if moved else "error",
                  detalle=f"{type(error).__name__}: {error}"[:300],
                  **{k: record[k] for k in ("name", "path", "parent")})
