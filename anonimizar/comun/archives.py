"""Abre comprimidos: .zip con Python; .7z y .rar con «bsdtar», que trae macOS."""
import io
import os
import re
import subprocess
import tempfile
import zipfile

SUFFIXES = (".zip", ".7z", ".rar")
MAGIC = (b"7z\xbc\xaf\x27\x1c", b"Rar!")
MAX_BYTES = 30_000_000
ENVIRONMENT = {**os.environ, "LC_ALL": "en_US.UTF-8"}


def _bsdtar(data, *options):
    """Necesita un archivo: se crea temporal y se borra al terminar."""
    with tempfile.NamedTemporaryFile() as archive:
        archive.write(data)
        archive.flush()
        return subprocess.run(["bsdtar", options[0], archive.name, *options[1:]],
                              capture_output=True, check=True, timeout=300,
                              env=ENVIRONMENT, stdin=subprocess.DEVNULL).stdout


def member_names(data):
    """Archivos que trae; None si no se puede abrir o está protegido."""
    try:
        if data.startswith(MAGIC):
            listing = _bsdtar(data, "-tf").decode("utf-8", errors="replace")
            return [name for name in listing.splitlines() if not name.endswith("/")]
        with zipfile.ZipFile(io.BytesIO(data)) as book:
            found = [i for i in book.infolist() if not i.is_dir()]
        locked = any(item.flag_bits & 1 for item in found)
        return None if locked else [item.filename for item in found]
    except (zipfile.BadZipFile, subprocess.SubprocessError):
        return None


def read_member(data, name, limit=None):
    """Contenido de un archivo, sin escribirlo en disco; None si es muy grande."""
    limit = limit or MAX_BYTES
    if data.startswith(MAGIC):
        literal = re.sub(r"([*?\[\]\\])", r"\\\1", name)
        found = _bsdtar(data, "-xOf", "--", literal)
        return found if len(found) < limit else None
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        return book.read(name) if book.getinfo(name).file_size < limit else None
