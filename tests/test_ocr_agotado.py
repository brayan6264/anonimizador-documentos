"""Si el lector local no alcanza a leer una página, la revisa la IA."""
import subprocess

import fitz

from anonimizar.lectura import words
from anonimizar.documentos.proceso import anonymize


class Vision:
    sees = True

    def __init__(self, found):
        self.found = found

    def find(self, text):
        return False, [], []

    def look(self, page):
        return True, self.found


def scan(monkeypatch):
    def hangs(image):
        raise subprocess.TimeoutExpired("tesseract", 90)

    monkeypatch.setattr(words.sys, "platform", "linux")
    monkeypatch.setattr(words.tesseract, "recognize", hangs)
    doc = fitz.open()
    doc.new_page().draw_rect((50, 50, 300, 100), fill=(0, 0, 0))
    return doc.tobytes()


def test_a_page_ocr_cannot_read_is_covered_where_the_ai_says(monkeypatch):
    found = [(fitz.Rect(50, 50, 300, 100), "3001234567", False)]
    result = anonymize("hv.pdf", scan(monkeypatch), Vision(found))
    assert result.data and result.pages == [1] and result.left == [1]


def test_that_page_is_listed_even_when_the_ai_finds_nothing(monkeypatch):
    result = anonymize("hv.pdf", scan(monkeypatch), Vision([]))
    assert result.data is None and result.left == [1]
