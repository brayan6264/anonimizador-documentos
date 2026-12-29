"""Qué se va a tocar: solo los archivos cuyo nombre dice que son hoja de vida."""
import re
from collections import Counter

from anonimizar.comun.archives import SUFFIXES
from anonimizar.comun.text import plain

DOCUMENT = re.compile(r"\.(pdf|docx?|jpe?g|png)$", re.I)
LARGEST = 2 * 10**9
NAMED = re.compile(r"hoja ?de ?vida|\bhv\b|\bfuhv\b|curriculum|\bcv\b")


def is_cv_name(name):
    return bool(DOCUMENT.search(name) and NAMED.search(plain(name)))


def archives(listing):
    """Los comprimidos que vale la pena abrir: uno enorme no se puede volver a armar."""
    return [{"id": e["ID"], "path": [e["Name"]]} for e in listing
            if not e["IsDir"] and e["Name"].lower().endswith(SUFFIXES)
            and e.get("Size", 0) <= LARGEST]


def tasks(listing, members, wanted=is_cv_name):
    """Una tarea por archivo de Drive; de un zip, con las hojas de vida que trae."""
    folders = Counter(e["Path"] for e in listing if e["IsDir"])
    ids = {e["Path"]: e["ID"] for e in listing if e["IsDir"]}
    files = [e for e in listing if not e["IsDir"]]
    twins = Counter(e["Path"] for e in files)
    out = []
    for entry in files:
        inner = [n for n in members.get(entry["ID"]) or [] if wanted(n.rsplit("/", 1)[-1])]
        closed = entry["Name"].lower().endswith(SUFFIXES) and not members.get(entry["ID"]) \
            and members.get(entry["ID"]) != []
        if not (inner or closed or wanted(entry["Name"])):
            continue
        folder = entry["Path"].rpartition("/")[0]
        task = {"id": entry["ID"], "name": entry["Name"], "path": entry["Path"],
                "parent": ids.get(folder), "members": inner or None}
        if closed:
            task["manual"] = "no se pudo abrir el comprimido (o pesa demasiado); revisar si trae hojas de vida"
        elif twins[entry["Path"]] > 1 or folders[folder] > 1:
            task["manual"] = "hay otro con el mismo nombre en la misma carpeta"
        elif inner and not entry["Name"].lower().endswith(".zip"):
            task["manual"] = "comprimido .rar o .7z: no se puede volver a armar"
        elif task["parent"] is None and folder:
            task["manual"] = "no se identificó su carpeta"
        out.append(task)
    return out


MATRIX = re.compile(r"matriz[ _]?2")


def is_contract_name(name):
    words = plain(name)  # la justificación de un contrato no es el contrato
    return name.lower().endswith(".pdf") and "contrato" in words and "justificaci" not in words


def contract_tasks(listing):
    """Los PDF de contrato de las carpetas «Matriz 2». Ningún comprimido de ellas trae contratos."""
    chosen = [e for e in listing if e["IsDir"]
              or MATRIX.search(plain(e["Path"])) and is_contract_name(e["Name"])]
    return tasks(chosen, {}, wanted=is_contract_name)
