"""Qué hay en una página: si es de una hoja de vida y qué datos muestra."""
from dataclasses import dataclass, field

from anonimizar.lectura import formato, udea
from anonimizar.lectura.datos import contacts, inside, lines
from anonimizar.lectura.words import page_words

FEW = 40


@dataclass
class Page:
    words: list
    ocr: bool
    fields: list  # campos fijos de un formato conocido
    is_cv: bool
    own: list  # datos del dueño de la hoja de vida
    secrets: list  # lo que la IA pide tapar en esta página
    seen: list = field(default_factory=list)  # cajas que la IA vio en la imagen


def read(page, ai):
    item = _text(page, ai)
    if not (item.ocr and getattr(ai, "sees", False)):
        return item
    is_cv, found = ai.look(page)
    # Si el OCR casi no leyó, manda lo que la IA ve para saber si es hoja de vida.
    item.is_cv = item.is_cv or (is_cv and len(item.words) < FEW)
    kept = [(box, text) for box, text, other in found if item.is_cv or not other]
    item.seen = [box for box, _ in kept]
    item.secrets = item.secrets + [text for _, text in kept]
    return item


def _text(page, ai):
    words, ocr = page_words(page)
    fields = formato.rects(words) or udea.rects(words)
    is_cv, own, others = ai.find("\n".join(lines(words))) if ai and words else (False, [], [])
    typed = contacts(inside(words, fields))
    cv = bool(fields) or is_cv
    if fields or not cv:  # lo demás ya lo cubren los campos; una ciudad suelta taparía de más
        own = [s for s in own if "@" in s or any(c.isdigit() for c in s)]
    if not cv:  # anexo: lo que la IA vio del dueño vale solo para esta página
        return Page(words, ocr, fields, cv, [], own)
    return Page(words, ocr, fields, cv, own + typed, own + others)
