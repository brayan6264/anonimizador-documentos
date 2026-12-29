import fitz

from anonimizar.lectura import words


def test_a_huge_page_is_not_rendered_bigger_than_ocr_can_read(monkeypatch):
    seen = []

    def fake(image):
        picture = fitz.Pixmap(image)
        seen.append(max(picture.width, picture.height))
        return ""

    monkeypatch.setattr(words.sys, "platform", "linux")
    monkeypatch.setattr(words.tesseract, "recognize", fake)
    page = fitz.open().new_page(width=4000, height=3000)
    words.page_words(page)
    assert seen and max(seen) <= words.LARGEST_SIDE
