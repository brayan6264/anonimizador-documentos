"""Ubica en la página los textos que hay que tapar."""
import fitz

from anonimizar.comun.text import squash

SHORTEST = 5  # con menos letras se taparían palabras sueltas del resto del documento


def locate(words, text):
    """Un rectángulo por cada línea de cada aparición de «text»."""
    wanted = squash(text)
    if len(wanted) < SHORTEST:
        return []
    parts = [squash(word) for _, word in words]
    joined = "".join(parts)
    owner = [i for i, part in enumerate(parts) for _ in part]
    found, at = [], joined.find(wanted)
    while at >= 0:
        lines = {}
        for index in sorted(set(owner[at:at + len(wanted)])):
            box = words[index][0]
            key = next((k for k in lines if abs(k - box.y0) < box.height / 2), box.y0)
            lines[key] = lines[key] | box if key in lines else fitz.Rect(box)
        found += list(lines.values())
        at = joined.find(wanted, at + len(wanted))
    return found
