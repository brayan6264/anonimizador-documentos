"""Lo que se ha hecho con cada archivo: permite retomar, informar y restaurar."""
import fcntl
import json
from datetime import datetime
from pathlib import Path


class Log:
    def __init__(self, folder):
        self.folder = Path(folder)
        (self.folder / "trabajo").mkdir(parents=True, exist_ok=True)
        self.file = self.folder / "bitacora.jsonl"

    def local(self, file_id, name):
        """Dónde queda la versión anonimizada antes de subirla."""
        return self.folder / "trabajo" / f"{file_id}{Path(name).suffix}"

    def write(self, file_id, **record):
        line = json.dumps({"id": file_id, "hora": f"{datetime.now():%F %T}", **record},
                          ensure_ascii=False)
        with self.file.open("a", encoding="utf-8") as out:
            fcntl.flock(out, fcntl.LOCK_EX)
            out.write(line + "\n")

    def state(self):
        """Último estado de cada archivo."""
        found = {}
        if self.file.exists():
            for line in self.file.read_text(encoding="utf-8").splitlines():
                record = json.loads(line)
                found[record["id"]] = {**found.get(record["id"], {}), **record}
        return found
