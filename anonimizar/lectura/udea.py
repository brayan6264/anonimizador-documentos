"""Formato propio de la UdeA (DI-TH-FO-046): cada dato está en la celda bajo su título."""
import fitz

from anonimizar.lectura.libres import locate

BIRTH, ADDRESS = "Lugar o municipio de nacimiento", "Dirección residencial"
PHONE, TOWN = "Número de teléfono", "Municipio de residencia"
EMAIL, DATE = "Correo electrónico", "Fecha de"
EDGE, TABLE, ROW = 4, 533, 15  # borde de celda, ancho de la tabla y alto de la fila


def rects(words):
    """Celdas a tapar; vacío si la página no es este formato."""
    found = {label: locate(words, label) for label in (BIRTH, ADDRESS, PHONE, TOWN, EMAIL)}
    if not found[BIRTH] or not found[ADDRESS]:
        return []
    birth = found[BIRTH][0]
    right = birth.x0 + TABLE
    dates = [box for box in locate(words, DATE) if abs(box.y0 - birth.y0) < ROW]
    limits = {BIRTH: dates, ADDRESS: found[PHONE], TOWN: found[EMAIL]}
    cells = []
    for label, boxes in found.items():
        for box in boxes[:1]:
            stop = limits.get(label)
            end = stop[0].x0 - EDGE if stop else right
            cells.append(fitz.Rect(box.x0 - EDGE, box.y1, end, box.y1 + ROW))
    if dates:  # día, mes y año de nacimiento, a la derecha del título «Fecha de»
        cells.append(fitz.Rect(dates[0].x0 + 45, birth.y1, right, birth.y1 + ROW))
    return cells
