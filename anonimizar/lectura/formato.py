"""Formato Único de Función Pública: los campos están siempre en el mismo sitio,
medidos desde los títulos «Fecha y lugar de nacimiento» y «Dirección de correspondencia»."""
import fitz

from anonimizar.lectura.libres import locate

LEFT, RIGHT = "FECHA Y LUGAR DE NACIMIENTO", "DIRECCIÓN DE CORRESPONDENCIA"
BETWEEN = 224  # distancia entre los dos títulos en la plantilla
# (x0, y0, x1, y1) desde la esquina del título izquierdo.
FIELDS = [
    (224, 10, 550, 38),                       # dirección
    (281, 39, 381, 53), (420, 39, 550, 53),   # país y departamento
    (281, 57, 381, 71),                       # municipio
    (281, 75, 381, 89), (424, 75, 550, 89),   # teléfono y correo
    (73, 19, 102, 38), (119, 19, 149, 38), (167, 19, 212, 38),  # día, mes, año
    (62, 40, 212, 54), (62, 58, 212, 72), (62, 77, 212, 91),    # lugar de nacimiento
]


def rects(words):
    """Campos a tapar; vacío si la página no es la primera del formato."""
    left, right = locate(words, LEFT), locate(words, RIGHT)
    if not left or not right:
        return []
    origin = left[0]
    scale = (right[0].x0 - origin.x0) / BETWEEN
    return [fitz.Rect(origin.x0 + a * scale, origin.y0 + b * scale,
                      origin.x0 + c * scale, origin.y0 + d * scale)
            for a, b, c, d in FIELDS]
