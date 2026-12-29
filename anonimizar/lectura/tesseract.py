"""OCR para Linux, donde no está el de Apple. Misma salida que «ocr.swift»."""
import subprocess


def boxes(tsv):
    """«x0 y0 x1 y1<tab>palabra» por línea, en fracciones de la página."""
    rows = [line.split("\t") for line in tsv.splitlines()[1:]]
    width, height = next((float(r[8]), float(r[9])) for r in rows if r[0] == "1")
    out = ""
    for row in rows:
        if row[0] != "5" or not row[11].strip():
            continue
        left, top, wide, tall = map(float, row[6:10])
        corner = (left / width, top / height, (left + wide) / width, (top + tall) / height)
        out += " ".join(f"{round(v, 6):g}" for v in corner) + f"\t{row[11]}\n"
    return out


def recognize(image):
    done = subprocess.run(["tesseract", image, "stdout", "-l", "spa+eng", "tsv"], check=True,
                          capture_output=True, text=True, timeout=90)
    return boxes(done.stdout)
