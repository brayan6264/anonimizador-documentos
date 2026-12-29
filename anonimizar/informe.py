"""Excel con lo que se hizo: «python -m anonimizar.informe»."""
import sys
from collections import Counter
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from anonimizar.ejecucion.bitacora import Log

OUT = "salida/Informe de anonimizacion.xlsx"
LABELS = {"hecho": "Anonimizado", "sin cambios": "Sin cambios", "manual": "Revisar a mano",
          "error": "Falló (no se cambió)", "simulado": "Simulado (no se cambió)",
          "por_mover": "Interrumpido", "restaurado": "Restaurado al original"}
HEAD = ("Dependencia", "Carpeta", "Archivo", "Estado", "Detalle", "Para revisar",
        "Documento anonimizado", "Original en respaldo", "Fecha")


def _link(file_id):
    return f"https://drive.google.com/file/d/{file_id}/view" if file_id else ""


def write(log, out=OUT):
    records = sorted(log.state().values(), key=lambda r: r["path"])
    book = Workbook()
    summary, sheet = book.active, book.create_sheet("Archivos")
    summary.title = "Resumen"
    summary.append(("Estado", "Archivos"))
    for state, count in Counter(r["estado"] for r in records).items():
        summary.append((LABELS[state], count))
    sheet.append(HEAD)
    for r in records:
        parts = r["path"].split("/")
        done = r["estado"] == "hecho"
        sheet.append((parts[1] if len(parts) > 2 else parts[0], "/".join(parts[:-1]), r["name"],
                      LABELS[r["estado"]], r.get("detalle", ""), ", ".join(r.get("revisar", [])),
                      _link(r["id"] if done else None),
                      _link(r.get("respaldo") if done else None), r["hora"]))
        for cell in sheet[sheet.max_row][6:8]:
            if cell.value:
                cell.hyperlink, cell.style = cell.value, "Hyperlink"
    for page, widths in ((summary, (30, 12)), (sheet, (30, 60, 40, 22, 45, 25, 40, 40, 18))):
        for letter, width in zip("ABCDEFGHI", widths):
            page.column_dimensions[letter].width = width
        for cell in page[1]:
            cell.font, cell.alignment = Font(bold=True), Alignment(wrap_text=True)
    sheet.freeze_panes, sheet.auto_filter.ref = "A2", sheet.dimensions
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    book.save(out)
    return out


if __name__ == "__main__":
    contracts = "--contratos" in sys.argv
    print(write(Log("datos/contratos"), "salida/Informe de contratos.xlsx") if contracts
          else write(Log("datos/anonimizacion")))
