"""Tapa los datos dentro de un .docx sin cambiar su formato."""
import html
import io
import re
import unicodedata
import zipfile

from anonimizar.lectura.datos import EMAIL, ID, PHONE
from anonimizar.lectura.libres import SHORTEST

TEXT = re.compile(r"(<w:t(?: [^>]*)?>)([^<]*)(</w:t>)")
PART = re.compile(r"word/(document|header\d*|footer\d*|footnotes)\.xml$")


def _fold(text):
    """Sin tildes ni mayúsculas, una letra por letra para conservar posiciones."""
    return "".join(unicodedata.normalize("NFKD", c)[0].lower()[0] for c in text)


def _hidden(text, secrets):
    spots, folded = set(), _fold(text)
    for secret in secrets:
        letters = re.sub(r"[\W_]", "", _fold(secret))
        if len(letters) >= SHORTEST:
            for found in re.finditer(r"[\W_]*".join(map(re.escape, letters)), folded):
                spots.update(range(*found.span()))
    for pattern in (EMAIL, PHONE, ID):
        for found in pattern.finditer(text):
            spots.update(range(*found.span(found.lastindex or 0)))
    return spots


def _paragraph(xml, secrets):
    nodes = [html.unescape(m[2]) for m in TEXT.finditer(xml)]
    spots = _hidden("".join(nodes), secrets)
    at, clean = 0, []
    for node in nodes:
        clean.append("".join("█" if at + i in spots else c for i, c in enumerate(node)))
        at += len(node)
    pieces = iter(clean)
    return TEXT.sub(lambda m: m[1] + html.escape(next(pieces), quote=False) + m[3], xml)


def redact(data, ai):
    """(nuevo .docx o None si no es hoja de vida o no cambió, si trae imágenes)."""
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        parts = {name: book.read(name) for name in book.namelist()}
    text = "\n".join(
        "".join(html.unescape(m[2]) for m in TEXT.finditer(piece))
        for name, raw in parts.items() if PART.match(name)
        for piece in raw.decode().split("</w:p>"))
    is_cv, own, others = ai.find(text)
    pictures = any(name.startswith("word/media/") for name in parts)
    if not is_cv:
        return None, pictures
    out, changed = io.BytesIO(), False
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as book:
        for name, raw in parts.items():
            new = raw
            if PART.match(name):
                new = "</w:p>".join(_paragraph(p, own + others)
                                    for p in raw.decode().split("</w:p>")).encode()
            elif name.endswith(".rels"):
                new = re.sub(rb'"mailto:[^"]*"', b'"mailto:"', raw)
            changed = changed or new != raw
            book.writestr(name, new)
    return (out.getvalue() if changed else None), pictures
