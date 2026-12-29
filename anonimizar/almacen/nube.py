"""Operaciones en Drive con rclone, siempre por identificador de archivo o carpeta."""
import json
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from anonimizar.config import setting

ROOT = setting("DRIVE_RAIZ")
BACKUP = setting("DRIVE_RESPALDO_HV")
CONTRACTS_BACKUP = setting("DRIVE_RESPALDO_CONTRATOS")


def _rclone(*args, timeout=1800):
    done = subprocess.run(["rclone", *args], capture_output=True, text=True, timeout=timeout)
    if done.returncode:
        raise RuntimeError("rclone: " + done.stderr.strip()[-200:])
    return done.stdout


class Drive:
    def __init__(self, remote, backup=BACKUP):
        self.remote, self.backup = remote, backup

    def _at(self, folder, path=""):
        return f"{self.remote},root_folder_id={folder or ROOT}:{path}"

    def _list(self, folder, prefix, *flags):
        out = _rclone("lsjson", *flags, self._at(folder), timeout=7200)
        return [{**e, "Path": prefix + e["Path"]} for e in json.loads(out)]

    def listing(self):
        """Dependencia por dependencia: leer todo de una vez omite carpetas."""
        found, level = [], [(ROOT, "")]
        for _ in range(2):
            entries = [e for folder, prefix in level for e in self._list(folder, prefix)]
            found += entries
            level = [(e["ID"], e["Path"] + "/") for e in entries if e["IsDir"]]
        with ThreadPoolExecutor(6) as pool:
            for entries in pool.map(lambda f: self._list(*f, "-R"), level):
                found += entries
        return found

    def files(self, folder):
        """Los archivos sueltos de una carpeta."""
        return json.loads(_rclone("lsjson", "--files-only", self._at(folder)))

    def read(self, file_id):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "archivo"
            _rclone("backend", "copyid", f"{self.remote}:", file_id, str(target))
            return target.read_bytes()

    def _entries(self, folder, name):
        """Los archivos de esa carpeta que tienen ese nombre."""
        out = _rclone("lsjson", "--files-only", "--hash", self._at(folder))
        return [e for e in json.loads(out) if e["Name"] == name]

    def md5(self, parent, name, file_id):
        """Huella del archivo, solo si en su carpeta sigue siendo ese mismo."""
        found = [e for e in self._entries(parent, name) if e["ID"] == file_id]
        if not found:
            raise RuntimeError("en la carpeta ya no está el mismo archivo")
        return found[0]["Hashes"]["md5"]

    def _saved(self, name):
        """La copia con ese nombre; se pregunta por ella sola, que el respaldo es enorme."""
        try:
            return [json.loads(_rclone("lsjson", "--stat", "--hash", self._at(self.backup, name)))]
        except RuntimeError as error:
            if "not found" not in str(error):
                raise
            return []

    def back_up(self, file_id, path, md5):
        """Copia el original al respaldo y devuelve el ID de la copia; nunca pisa otra.
        Va suelta, con el ID en el nombre: crear carpetas en paralelo las repite."""
        original = Path(path)
        copy = f"{original.stem} ({file_id}){original.suffix}"
        saved = self._saved(copy)
        if not saved:
            _rclone("backend", "copyid", f"{self.remote}:", file_id, self._at(self.backup, copy))
            saved = self._saved(copy)
        same = [e["ID"] for e in saved if e["Hashes"]["md5"] == md5]
        if not same:
            raise RuntimeError("en el respaldo hay otra copia distinta, o la copia falló")
        return same[0]

    def overwrite(self, local, parent, name):
        """Mismo ID y mismos enlaces; cambia el contenido."""
        _rclone("copyto", "--ignore-times", str(local), self._at(parent, name))

    def restore(self, copy, parent, name):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "original"
            target.write_bytes(self.read(copy))
            self.overwrite(target, parent, name)
