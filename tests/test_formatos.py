import io
import zipfile

import fitz

from anonimizar.documentos.comprimido import rebuild
from anonimizar.documentos.formatos import process
from tests.test_anonimizar import Fake


def docx(*paragraphs, media=False):
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        body = "".join(f"<w:p>{p}</w:p>" for p in paragraphs)
        book.writestr("word/document.xml", f"<w:document><w:body>{body}</w:body></w:document>")
        book.writestr("word/_rels/document.xml.rels",
                      '<Relationships><Relationship Target="mailto:ana@x.co"/></Relationships>')
        if media:
            book.writestr("word/media/a.png", b"x")
    return out.getvalue()


def run(text):
    return f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'


def parts(data):
    with zipfile.ZipFile(io.BytesIO(data)) as book:
        return {n: book.read(n).decode() for n in book.namelist()}


def test_word_loses_data_split_between_runs():
    data = docx(run("Perfil de Ana, cel 311") + run("1111111 correo ana@x.co"))
    result = process("hv.docx", data, Fake())
    text = "".join(parts(result.data).values())
    assert "1111111" not in text and "311" not in text and "ana@x.co" not in text
    assert "Perfil de Ana" in text and result.kind == "word" and not result.left


def test_word_with_pictures_is_flagged_for_review():
    assert process("hv.docx", docx(run("Perfil cel 3111111111"), media=True), Fake()).left


def test_an_image_comes_back_as_the_same_kind_and_size():
    page = fitz.open().new_page(width=400, height=200)
    page.insert_text((20, 60), "Perfil Ana celular 3111111111", fontsize=18)
    original = page.get_pixmap(dpi=144).tobytes("png")
    result = process("hv.PNG", original, Fake())
    before, after = fitz.Pixmap(original), fitz.Pixmap(result.data)
    assert result.data.startswith(b"\x89PNG") and result.data != original
    assert (after.width, after.height) == (before.width, before.height)


def test_the_zip_keeps_every_other_file_and_the_accents():
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as book:
        book.writestr("Área/HV.pdf", b"old")
        book.writestr("Área/contrato.pdf", b"contract")
    with zipfile.ZipFile(io.BytesIO(rebuild(out.getvalue(), {"Área/HV.pdf": b"new"}))) as book:
        assert book.namelist() == ["Área/HV.pdf", "Área/contrato.pdf"]
        assert book.read("Área/HV.pdf") == b"new" and book.read("Área/contrato.pdf") == b"contract"
