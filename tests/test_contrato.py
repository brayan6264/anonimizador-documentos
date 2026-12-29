import fitz

from anonimizar.documentos import contrato
from anonimizar.documentos.contrato import process
from anonimizar.almacen.seleccion import contract_tasks

MAIL, BOSS = "persona24@ejemplo.org", "jefe.centro@entidad.edu.co"


def contract(*, signed=True):
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((60, 80), "CONTRATO DE PRESTACIÓN DE SERVICIOS -EJECUCIÓN PERSONAL-")
    if signed:
        for x, mail, role in ((60, MAIL, "EL CONTRATISTA"), (320, BOSS, "EL INTERVENTOR")):
            page.insert_text((x, 400), f"Email : {mail}", fontsize=10)
            page.insert_text((x, 425), role)
    doc.new_page().insert_text((60, 90), f"Enviado a {MAIL} para su firma y a {BOSS}.")
    return doc.tobytes()


def text_of(data):
    with fitz.open(stream=data, filetype="pdf") as doc:
        return " ".join(page.get_text() for page in doc)


def test_only_the_contractors_email_disappears_from_every_page():
    result = process("c.pdf", contract(), None)
    text = text_of(result.data)
    assert MAIL not in text and text.count(BOSS) == 2
    assert result.pages == [1, 2] and not result.left


def test_a_document_without_the_signature_block_is_not_touched():
    assert process("c.pdf", contract(signed=False), None).data is None


def test_another_kind_of_document_is_not_touched():
    doc = fitz.open()
    doc.new_page().insert_text((60, 400), f"EL CONTRATISTA {MAIL}")
    assert process("x.pdf", doc.tobytes(), None).data is None


def test_the_signature_block_may_be_split_between_two_pages():
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((60, 80), "CONTRATO DE PRESTACIÓN DE SERVICIOS -EJECUCIÓN PERSONAL-")
    page.insert_text((60, 700), f"Email : {MAIL}", fontsize=10)
    page.insert_text((320, 700), f"Email : {BOSS}", fontsize=10)
    doc.new_page().insert_text((60, 60), "EL CONTRATISTA")
    result = process("c.pdf", doc.tobytes(), None)
    assert result.pages == [1] and BOSS in text_of(result.data)
    assert MAIL not in text_of(result.data)


def test_only_contract_pdfs_under_matrix_two_are_selected():
    def entry(path, ident, folder=False):
        return {"Path": path, "Name": path.rsplit("/", 1)[-1], "ID": ident, "IsDir": folder}

    listing = [entry("F/Matriz 2", "M", True), entry("F/Matriz 1", "N", True),
               entry("F/Matriz 2/231_CONTRATO_Ana.pdf", "1"), entry("F/Matriz 2/CDP.pdf", "2"),
               entry("F/Matriz 2/Justificación de contrato Ana.pdf", "6"),
               entry("F/Matriz 1/231_CONTRATO_Luis.pdf", "3"),
               entry("F/Matriz 2/contratos.zip", "4"), entry("F/Matriz 2/Contrato.xlsx", "5")]
    [task] = contract_tasks(listing)
    assert task["id"] == "1" and task["parent"] == "M" and not task.get("manual")


def test_a_contract_without_the_email_is_left_for_a_person():
    assert process("c.pdf", contract(signed=False), None).left


def test_an_email_cut_short_by_its_cell_is_covered_everywhere():
    doc = fitz.open(stream=contract(signed=False), filetype="pdf")
    doc[0].insert_text((60, 400), "Email : persona24@ej", fontsize=10)
    doc[0].insert_text((60, 425), "EL CONTRATISTA")
    result = process("c.pdf", doc.tobytes(), None)
    assert "persona24" not in text_of(result.data) and result.pages == [1, 2]


def test_a_scanned_contract_is_read_by_ocr(monkeypatch):
    def word(x, y, text):
        return fitz.Rect(x, y, x + 100, y + 10), text

    seen = [word(60, 80, "EJECUCIÓN"), word(170, 80, "PERSONAL"), word(70, 390, MAIL),
            word(60, 415, "CONTRATISTA")]
    covered = []
    monkeypatch.setattr(contrato, "page_words",
                        lambda page: ([] if covered else seen, True))
    monkeypatch.setattr(contrato, "_redact", lambda page, boxes: covered.extend(boxes))
    scan = fitz.open()
    scan.new_page()
    assert process("c.pdf", scan.tobytes(), None).pages == [1] and covered


def signed_as(label, *, after=""):
    doc = fitz.open(stream=contract(signed=False), filetype="pdf")
    doc[0].insert_text((60, 400), f"Email : {MAIL}", fontsize=10)
    doc[0].insert_text((60, 425), f"{label} {after}".strip())
    return doc.tobytes()


def test_the_signature_label_may_be_written_in_lower_case():
    result = process("c.pdf", signed_as("El contratista"), None)
    assert MAIL not in text_of(result.data) and result.pages == [1, 2]


def test_a_sentence_about_the_contractor_is_not_a_signature():
    assert process("c.pdf", signed_as("El contratista", after="deberá"), None).data is None
