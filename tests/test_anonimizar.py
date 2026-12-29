import fitz

from anonimizar.lectura.formato import rects
from anonimizar.lectura.libres import locate
from anonimizar.documentos.proceso import anonymize
from anonimizar.lectura.words import page_words


def form():
    """Sección 1 del formato de Función Pública, con sus posiciones reales."""
    doc = fitz.open()
    page = doc.new_page(width=600, height=842)
    for x, y, text in ((26, 256, "FECHA Y LUGAR DE NACIMIENTO"),
                       (250, 256, "DIRECCIÓN DE CORRESPONDENCIA"),
                       (250, 273, "CARRERA 99 # 10-20"), (26, 297, "PAÍS"),
                       (94, 297, "Narnia"), (250, 332, "TELÉFONO"),
                       (309, 332, "3000000000"), (411, 332, "EMAIL"),
                       (448, 332, "ana@ejemplo.org"), (26, 200, "ANA PEREZ")):
        page.insert_text((x, y), text, fontsize=7)
    return doc.tobytes()


def text_of(data):
    with fitz.open(stream=data, filetype="pdf") as doc:
        return " ".join(page.get_text() for page in doc)


def test_the_form_loses_contact_and_birth_data_and_keeps_the_rest():
    result = anonymize("hv.pdf", form(), ai=None)
    text = text_of(result.data)
    for secret in ("CARRERA 99", "3000000000", "ana@ejemplo.org", "Narnia"):
        assert secret not in text
    for kept in ("ANA PEREZ", "TELÉFONO", "EMAIL", "CORRESPONDENCIA", "PAÍS"):
        assert kept in text
    assert result.kind == "formato"


def test_a_page_without_the_two_headers_is_not_the_form():
    doc = fitz.open()
    doc.new_page().insert_text((50, 50), "DIRECCIÓN DE CORRESPONDENCIA")
    assert rects(page_words(doc[0])[0]) == []


def test_locates_a_text_split_in_several_words():
    words = [(fitz.Rect(0, 0, 10, 8), "Calle"), (fitz.Rect(12, 0, 20, 8), "80"),
             (fitz.Rect(22, 0, 40, 8), "#44-52"), (fitz.Rect(60, 0, 80, 8), "Perfil")]
    assert locate(words, "Calle 80 #44-52") == [fitz.Rect(0, 0, 40, 8)]
    assert locate(words, "80") == []  # demasiado corto: taparía de más


class Fake:
    def find(self, text):
        return ("Perfil" in text, ["3111111111"] if "Perfil" in text else [], [])


def free(*pages):
    doc = fitz.open()
    for text in pages:
        doc.new_page().insert_text((50, 80), text)
    return doc.tobytes()


def test_a_free_cv_loses_what_the_ai_points_out():
    result = anonymize("cv.pdf", free("Perfil Ana celular 3111111111"), ai=Fake())
    assert "3111111111" not in text_of(result.data) and "Ana" in text_of(result.data)


def test_every_phone_and_email_of_a_cv_page_goes_even_if_the_ai_misses_it():
    page = "Perfil Referencias Luis luis@x.co 320 555 1234 cedula 10.000.002 2016 303385"
    text = text_of(anonymize("cv.pdf", free(page), ai=Fake()).data)
    assert "luis@x.co" not in text and "555" not in text and "607" not in text
    assert "303385" in text and "2016" in text and "Luis" in text


def test_the_owners_data_also_goes_from_attached_pages():
    attached = "Registro tributario 3 1 1 1 1 1 1 1 1 1 Empresa 6045551234"
    result = anonymize("cv.pdf", free("Perfil Ana 3111111111", attached), ai=Fake())
    text = text_of(result.data)
    assert "1 1 1" not in text and "6045551234" in text and result.pages == [1, 2]


def test_something_that_is_not_a_cv_is_left_alone():
    result = anonymize("x.pdf", free("Diploma de Ana 3111111111"), ai=Fake())
    assert result.data is None and result.kind == "no es hoja de vida"


def udea_form():
    """Formato de la UdeA: el valor va en la celda debajo de su título."""
    doc = fitz.open()
    page = doc.new_page(width=612, height=1008)
    for x, y, text in (
            (41, 262, "Lugar o municipio de nacimiento:"), (50, 275, "Narnia"),
            (431, 264, "Fecha de"), (482, 275, "07"),
            (41, 300, "Dirección residencial (carrera, calle):"), (50, 313, "CALLE 9 # 9-9"),
            (395, 300, "Número de teléfono fijo y celular:"), (400, 313, "3222222222"),
            (41, 326, "Municipio de residencia:"), (50, 339, "Oz"),
            (245, 326, "Correo electrónico (e-mail):"), (250, 339, "ana@ejemplo.org"),
            (41, 200, "Municipio de expedición:"), (50, 213, "Lorien")):
        page.insert_text((x, y), text, fontsize=8)
    return doc.tobytes()


def test_the_university_form_loses_the_same_data():
    result = anonymize("hv.pdf", udea_form(), ai=None)
    text = text_of(result.data)
    for secret in ("Narnia", "07", "CALLE 9", "3222222222", "Oz", "ana@ejemplo.org"):
        assert secret not in text
    assert "Lorien" in text and "Correo" in text and result.kind == "formato"


def test_covering_a_line_does_not_erase_the_one_right_below():
    doc = fitz.open()
    page = doc.new_page()
    frame = fitz.Pixmap(fitz.csRGB, (0, 0, 2, 2))
    frame.clear_with(255)
    # Un marco que es imagen, detrás del texto (como la hoja de firma de SIGEP).
    page.insert_image(fitz.Rect(30, 40, 560, 160), pixmap=frame, keep_proportion=False)
    page.insert_text((50, 80), "Perfil correo ana.perez@ejemplo.org", fontsize=10)
    page.insert_text((50, 90), "Ana Maria Perez Gomez nombre completo", fontsize=10)
    white = fitz.Pixmap(fitz.csRGB, (0, 0, 2, 2))
    white.clear_with(255)
    # Una imagen lejos del texto (como el código QR de SIGEP) obliga a usar OCR.
    page.insert_image(fitz.Rect(300, 300, 590, 700), pixmap=white, keep_proportion=False)
    text = text_of(anonymize("cv.pdf", doc.tobytes(), ai=Fake()).data)
    assert "ejemplo.org" not in text and "Ana Maria Perez Gomez nombre completo" in text


def test_attached_pages_also_lose_the_address_and_phone_they_state_for_the_owner():
    attached = "Registro tributario CR 30 31 2 tel 3 0 0 0 0 0 0 0 0 7 Empresa 6045551234"

    class Rut(Fake):
        def find(self, text):
            if "Registro" in text:
                return False, ["CR 30 31 2", "3000000007"], []
            return super().find(text)

    text = text_of(anonymize("cv.pdf", free("Perfil Ana", attached), ai=Rut()).data)
    assert "CR 30" not in text and "7 6 6" not in text
    assert "Registro" in text and "6045551234" in text


def test_the_id_number_goes_from_every_page_however_it_is_written():
    attached = "Registro tributario NIT 1 0 0 0 0 0 0 0 0 1 1 y CC 1.000.000.001 Empresa 900000000"

    class Sigep(Fake):
        def find(self, text):
            own = ["1000000001"] if "Perfil" in text else []
            return "Perfil" in text, own, []

    text = text_of(anonymize("cv.pdf", free("Perfil Ana No. 1000000001", attached), ai=Sigep()).data)
    assert "000.000" not in text and "0 0 0 0 0" not in text
    assert "Ana" in text and "900000000" in text
