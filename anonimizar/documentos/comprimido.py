"""Vuelve a armar un zip cambiando solo las hojas de vida."""
import io
import zipfile

UTF8 = 0x800


def _name(info):
    """Muchos zip guardan UTF-8 sin declararlo; así no se dañan las tildes."""
    if info.flag_bits & UTF8:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("utf-8")
    except UnicodeError:
        return info.filename


def rebuild(data, replaced):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(out, "w") as new:
        for info in old.infolist():
            content = replaced.get(info.filename, None)
            entry = zipfile.ZipInfo(_name(info), info.date_time)
            entry.compress_type, entry.external_attr = info.compress_type, info.external_attr
            new.writestr(entry, old.read(info) if content is None else content)
    return out.getvalue()
