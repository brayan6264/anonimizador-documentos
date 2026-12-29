"""Reconoce teléfonos, correos y cédulas, y lee lo que hay escrito en una página."""
import re

from anonimizar.comun.text import squash

EMAIL = re.compile(r"[\w.+-]+\s?@\s?[\w-]+(?:\.[\w-]+)+")
# Celular (10 dígitos que empiezan por 3) o fijo con indicativo 60x.
PHONE = re.compile(r"(?<![\d.,])(?:\+?57[ -]?)?(?:3\d{2}|60\d)"
                   r"[ -]?\d{3}[ -]?(?:\d{4}|\d{2}[ -]\d{2})(?![\d.,])")
# Un número rotulado como cédula, con o sin puntos.
ID = re.compile(r"(?i)(?<![a-zá-ú])(?:c\.? ?c\.?|c[eé]dula(?: de ciudadan[ií]a)?)"
                r"(?: ?(?:n[o°º]\.?|número))?[ :#]*(\d[\d.]{4,13}\d)")
GAP = 2.5  # separación, en altos de letra, a partir de la cual es otra columna


def lines(words):
    """Texto por renglón; una separación grande (otra celda) corta el renglón."""
    out, previous = [], None
    for box, word in words:
        near = (previous and abs(box.y0 - previous.y0) < box.height / 2
                and 0 <= box.x0 - previous.x1 < GAP * box.height)
        if near:
            out[-1] += " " + word
        else:
            out.append(word)
        previous = box
    return out


def contacts(words):
    """Teléfonos, correos y cédulas que se reconocen sin ayuda de la IA."""
    return [found[found.lastindex or 0] for line in lines(words)
            for pattern in (EMAIL, PHONE, ID) for found in pattern.finditer(line)]


def identifying(secret):
    """Solo un correo o un número largo se puede buscar en todo el documento."""
    return "@" in secret or len(re.sub(r"\D", "", squash(secret))) >= 7


def inside(words, boxes):
    """Las palabras cuyo centro cae en alguno de los campos."""
    return [(box, word) for box, word in words
            if any(area.contains((box.tl + box.br) / 2) for area in boxes)]
