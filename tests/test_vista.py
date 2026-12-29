import json
from types import SimpleNamespace

import fitz

from anonimizar.documentos.proceso import anonymize
from anonimizar.ia.vista import look


def scan(text):
    """Una página que es solo una imagen, sin texto que leer."""
    source = fitz.open().new_page(width=300, height=300)
    source.insert_text((30, 60), text, fontsize=14)
    doc = fitz.open()
    doc.new_page(width=300, height=300).insert_image(source.rect, pixmap=source.get_pixmap(dpi=144))
    return doc.tobytes()


class Eyes:
    """La IA que ve la imagen: señala una caja donde el OCR no leyó nada."""
    sees = True

    def __init__(self, is_cv, other=False):
        self.answer = is_cv, [(fitz.Rect(20, 40, 280, 70), "zzzzzz", other)]

    def find(self, text):
        return False, [], []

    def look(self, page):
        return self.answer


def dark_pixels(data):
    with fitz.open(stream=data, filetype="pdf") as doc:
        return sum(1 for v in doc[0].get_pixmap(colorspace=fitz.csGRAY).samples if v < 100)


def test_what_the_ai_sees_is_covered_even_if_no_text_was_read():
    result = anonymize("cv.pdf", scan("###"), ai=Eyes(is_cv=True))
    assert result.pages == [1] and dark_pixels(result.data) == 0


def test_a_page_that_is_not_a_cv_stays_untouched():
    assert anonymize("x.pdf", scan("###"), ai=Eyes(is_cv=False)).data is None


def test_reads_the_boxes_strip_by_strip_in_page_coordinates():
    def create(**kwargs):
        content = json.dumps({"es_hoja_de_vida": True, "datos": [
            {"texto": "300", "caja": [0, 0, 500, 500], "de_otra_persona": False},
            {"texto": "mala", "caja": [1, 2]}]})
        return SimpleNamespace(usage=None, choices=[
            SimpleNamespace(message=SimpleNamespace(content=content))])

    ai = SimpleNamespace(_model="m", _count=lambda usage: None, _client=SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))))
    is_cv, found = look(ai, fitz.open().new_page(width=1000, height=900))
    assert is_cv and len(found) == 3  # una caja válida por franja
    assert found[0][0].x1 == 500 + 3 and found[1][0].y0 > 200
