"""Contratos de prestación de servicios: tapa solo el correo del contratista.
Es el que está sobre «EL CONTRATISTA»; no necesita IA."""
import fitz

from anonimizar.comun.text import squash

from anonimizar.lectura.libres import locate
from anonimizar.documentos.proceso import Result, _redact
from anonimizar.lectura.words import page_words

KIND = squash("EJECUCIÓN PERSONAL")
ABOVE = 90  # puntos entre el correo y el rótulo de la firma
TOP = 150  # un rótulo así de alto viene de la página anterior


def _mails(words):
    """Con «@» basta: la casilla a veces corta el correo antes del punto."""
    return [(box, word.strip(".,:;")) for box, word in words if "@" in word]


def _column(label, mails):
    near = [(abs(box.x0 - label.x0), mail) for box, mail in mails
            if abs(box.x0 - label.x0) < 120]
    return min(near)[1] if near else None


def _labels(words):
    """El rótulo de la firma, «EL CONTRATISTA» o «El contratista»; no una frase."""
    for i, (box, word) in enumerate(words):
        if word.strip(".,:") == "CONTRATISTA":
            yield box
        elif word == "contratista" and i and words[i - 1][1] == "El":
            if i + 1 == len(words) or not words[i + 1][1][:1].islower():
                yield box


def _signer(pages):
    """El correo de la columna «EL CONTRATISTA», o nada. La firma puede quedar partida:
    los correos al final de una página y el rótulo al comienzo de la siguiente."""
    before = []
    for words in pages:
        mails = _mails(words)
        for label in _labels(words):
            above = [m for m in mails if 0 < label.y0 - m[0].y0 < ABOVE]
            if not above and label.y0 < TOP and before:
                last = max(box.y0 for box, _ in before)
                above = [m for m in before if last - m[0].y0 < ABOVE]
            if mail := _column(label, above):
                return mail
        before = mails
    return None


def process(name, data, ai):
    doc = fitz.open(stream=data, filetype="pdf")
    doc.bake()  # la firma pasa a ser parte de la página
    pages = [page_words(page)[0] for page in doc]  # con OCR si la página es un escaneo
    if KIND not in squash(" ".join(word for words in pages for _, word in words)):
        return Result(None, "no es contrato de ejecución personal")
    mail = _signer(pages)
    if not mail:
        return Result(None, "contrato sin correo del contratista en la firma",
                      left=["buscar el correo a mano"])
    result = Result(None, "correo del contratista tapado")
    for number, (page, words) in enumerate(zip(doc, pages), start=1):
        boxes = locate(words, mail)
        if boxes:
            _redact(page, boxes)
            result.pages.append(number)
            if locate(page_words(page)[0], mail):
                result.left.append(number)
    doc.set_metadata({})
    doc.del_xml_metadata()
    result.data = doc.tobytes(garbage=4, deflate=True)
    return result
