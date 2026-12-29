"""De un archivo original a su versión anonimizada."""
from dataclasses import dataclass, field

import fitz

from anonimizar.lectura.datos import contacts, identifying
from anonimizar.lectura.libres import locate
from anonimizar.lectura.pagina import read
from anonimizar.lectura.words import UNREAD, page_words

GRAY = (0.82, 0.82, 0.82)


@dataclass
class Result:
    data: bytes | None
    kind: str
    pages: list = field(default_factory=list)
    ocr: bool = False
    left: list = field(default_factory=list)  # páginas donde aún se ve un contacto


def _fitted(box, visible):
    """Sobre letra visible basta tocarla; con el alto completo se borraría el renglón vecino.
    En un escaneo la letra está en la imagen y hay que cubrirla entera."""
    inner = box + (0, box.height * 0.22, 0, -box.height * 0.22)
    return inner if any(span.intersects(inner) for span in visible) else box


def _redact(page, boxes, loose=()):
    visible = [fitz.Rect(span["bbox"]) for span in page.get_texttrace()
               if span["type"] != 3 and span["opacity"] > 0]
    for box in boxes:
        page.add_redact_annot(_fitted(box, visible), fill=GRAY)
    for box in loose:  # aproximadas: se cubren tal cual
        page.add_redact_annot(box, fill=GRAY)
    page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_PIXELS,
                          graphics=fitz.PDF_REDACT_LINE_ART_REMOVE_IF_COVERED)


def _boxes(seen, owner):
    """En la hoja de vida se tapa todo contacto; en los anexos, solo los del dueño."""
    secrets = seen.secrets + owner
    if seen.is_cv:
        secrets = secrets + contacts(seen.words)
    return seen.fields + [box for secret in secrets for box in locate(seen.words, secret)]


def _unread(seen):
    """Páginas que solo vio la IA, con menos precisión: quedan para revisar."""
    return [number for number, item in enumerate(seen, start=1) if item.ocr == UNREAD]


def anonymize(name, data, ai):
    """Tapa borrando el contenido; «data» es None si no hay nada que cambiar."""
    doc = fitz.open(stream=data, filetype="pdf")
    doc.bake()  # los campos de formulario pasan a ser parte de la página
    for page in doc:
        page.remove_rotation()
    seen = [read(page, ai) for page in doc]
    if not any(item.is_cv for item in seen):
        return Result(None, "no es hoja de vida", left=_unread(seen))
    owner = [s for item in seen for s in item.own if identifying(s)]
    result = Result(None, "formato" if any(item.fields for item in seen) else "libre",
                    left=_unread(seen))
    for number, (page, item) in enumerate(zip(doc, seen), start=1):
        boxes = _boxes(item, owner)
        if not (boxes or item.seen):
            continue
        _redact(page, boxes, item.seen)
        result.pages.append(number)
        result.ocr = result.ocr or item.ocr
        if item.is_cv and item.ocr != UNREAD and contacts(page_words(page)[0]):
            result.left.append(number)
    if not result.pages:
        return Result(None, "sin datos que tapar", left=result.left)
    doc.set_metadata({})
    doc.del_xml_metadata()
    result.data = doc.tobytes(garbage=4, deflate=True)
    return result
