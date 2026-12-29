"""Qué trae cada comprimido; se anota para no volver a bajarlo."""
import json
from pathlib import Path

from anonimizar.comun.archives import SUFFIXES, member_names

LISTS = Path("datos") / "zips.json"
IGNORED = ("desktop.ini", ".ds_store", "thumbs.db")


def list_zips(files, get):
    """Si un comprimido no se pudo bajar, se intenta otra vez en la próxima corrida."""
    lists = json.loads(LISTS.read_text()) if LISTS.exists() else {}
    for item in files:
        if item["id"] in lists or not item["path"][-1].lower().endswith(SUFFIXES):
            continue
        data = get(item["id"])
        if data is not None:
            names = member_names(data)
            lists[item["id"]] = names and [
                n for n in names if not n.startswith("__MACOSX")
                and n.rsplit("/", 1)[-1].lower() not in IGNORED]
    LISTS.parent.mkdir(exist_ok=True)
    LISTS.write_text(json.dumps(lists))
    return lists
