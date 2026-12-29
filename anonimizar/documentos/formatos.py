"""Anonimiza un archivo según su tipo y lo devuelve en el mismo tipo."""
import fitz

from anonimizar.documentos.proceso import Result, anonymize
from anonimizar.documentos.word import redact


def _image(name, data, kind, ai):
    original = fitz.Pixmap(data)
    picture = fitz.open(stream=data, filetype=kind)
    result = anonymize(name, picture.convert_to_pdf(), ai)
    if result.data:
        with fitz.open(stream=result.data, filetype="pdf") as doc:
            zoom = original.width / doc[0].rect.width
            pixels = doc[0].get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            result.data = pixels.tobytes("png" if kind == "png" else "jpeg")
    return result


def process(name, data, ai):
    kind = name.rsplit(".", 1)[-1].lower()
    if kind == "docx":
        new, pictures = redact(data, ai)
        return Result(new, "word" if new else "sin datos que tapar", [1] if new else [],
                      left=["imágenes"] if pictures else [])
    if kind in ("png", "jpg", "jpeg"):
        return _image(name, data, "png" if data.startswith(b"\x89PNG") else "jpg", ai)
    if kind == "pdf":
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise ValueError("PDF protegido con contraseña")
        return anonymize(name, data, ai)
    raise ValueError(f"formato .{kind} no soportado")
