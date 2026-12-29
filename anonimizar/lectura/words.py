"""Palabras de una página con su posición: del texto del PDF o, si es imagen, por OCR."""
import subprocess
import sys
import tempfile
from pathlib import Path

import fitz

from anonimizar.lectura import tesseract

SOURCE = Path(__file__).with_name("ocr.swift")
BINARY = Path("datos") / "ocr"
RESOLUTIONS = (220, 150, 300)
UNREAD = "sin leer"  # el OCR no alcanzó: la página la tiene que ver la IA
LARGEST_SIDE = 4000  # píxeles; una carta a 300 ppp mide 3300
# Con pocas palabras y muchos trazos, o imágenes grandes, hay texto que no está como texto.
MIN_WORDS, OUTLINED, IMAGE_SHARE = 25, 200, 0.15


def _binary():
    if not BINARY.exists():
        BINARY.parent.mkdir(exist_ok=True)
        subprocess.run(["swiftc", "-O", str(SOURCE), "-o", str(BINARY)], check=True)
    return BINARY


def _recognize(page, dpi):
    with tempfile.NamedTemporaryFile(suffix=".png") as image:
        zoom = min(dpi / 72, LARGEST_SIDE / max(page.rect.width, page.rect.height))
        page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(image.name)
        if sys.platform != "darwin":
            return tesseract.recognize(image.name)
        return subprocess.run([str(_binary().resolve()), image.name], check=True,
                              capture_output=True, text=True, timeout=180).stdout


def _ocr(page):
    # Vision a veces no devuelve nada a una resolución y sí a otra.
    out = next(filter(None, (_recognize(page, dpi) for dpi in RESOLUTIONS)), "")
    width, height = page.rect.width, page.rect.height
    for line in out.splitlines():
        box, _, word = line.partition("\t")
        x0, y0, x1, y1 = map(float, box.split())
        yield fitz.Rect(x0 * width, y0 * height, x1 * width, y1 * height), word


def _image_share(page):
    area = sum(abs(fitz.Rect(i["bbox"]) & page.rect) for i in page.get_image_info())
    return area / abs(page.rect)


def _has_text(page):
    """El texto está escrito en la página y no hay imágenes grandes con más texto."""
    words = page.get_text("words")
    drawn = len(words) < MIN_WORDS and len(page.get_drawings()) > OUTLINED
    return bool(words) and not drawn and _image_share(page) < IMAGE_SHARE


def page_words(page):
    """(palabras, si hubo que usar OCR)."""
    if _has_text(page):
        return [(fitz.Rect(w[:4]), w[4]) for w in page.get_text("words")], False
    try:
        return list(_ocr(page)), True
    except subprocess.TimeoutExpired:
        return [], UNREAD
