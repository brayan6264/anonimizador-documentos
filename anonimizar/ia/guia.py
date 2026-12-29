"""Glosario común de las instrucciones. Además de guiar, hace que pasen el mínimo de la caché."""

GUIDE = """GUÍA DE REFERENCIA (documentos colombianos). Los ejemplos de esta guía son inventados:
sirven para reconocer formas y NUNCA se devuelven como datos encontrados.

CÉDULA O DOCUMENTO DE IDENTIDAD
- Aparece como «C.C.», «CC», «cédula», «cédula de ciudadanía», «documento», «identificación»,
  «No. de documento», «identificado con» o «cédula de extranjería».
- Puede ir con puntos (12.345.678), sin ellos (12345678), con espacios o con cada dígito en su
  propia casilla, como en los formularios de la DIAN y en algunos formatos de hoja de vida.
- En un RUT, el NIT de una persona natural es su cédula (casilla del NIT y casilla del número de
  identificación); el dígito de verificación puede ir aparte. El NIT de una empresa no cuenta.
- No son cédulas: números de contrato, resolución, radicado, formulario, póliza, factura,
  certificado, número bajo el código de barras de un formulario, matrícula o tarjeta profesional
  ni montos.
- El respaldo de la cédula trae un renglón impreso junto al código de barras, con la forma
  A-0000000-00000000-M-0012345678-20100101: su parte del número de cédula SÍ es la cédula.

DIRECCIÓN DE RESIDENCIA O CORRESPONDENCIA
- Suele tener la forma «Calle 00 # 00-00», «Cra.», «Carrera», «Cl.», «Av.», «Avenida»,
  «Diagonal», «Transversal», «Circular», «Manzana», «Casa», «Vereda», «Finca» o «Kilómetro».
- Incluye el complemento que la acompaña: barrio, unidad, torre, bloque, apartamento, interior,
  y la ciudad cuando va en el mismo renglón o campo como parte de la dirección.
- No cuentan las direcciones de empresas, universidades, hospitales, entidades públicas ni las
  que vienen en membretes o pies de página institucionales.

TELÉFONOS Y CELULARES
- Celular: diez dígitos que empiezan por 3, a veces con +57, espacios, puntos o guiones.
- Fijo: siete dígitos, o diez que empiezan por 60 y el indicativo de la ciudad; puede traer
  extensión. Aparece como «Tel.», «Teléfono», «Cel.», «Móvil», «Contacto» o «WhatsApp».
- No son teléfonos: cédulas, NIT, códigos, fechas, cifras de dinero ni números de cuenta.

CORREOS ELECTRÓNICOS
- Cualquier texto con la forma usuario@dominio, sea personal, universitario o laboral. El OCR
  puede separar la arroba o partir el correo en dos renglones: es el mismo dato.

FECHA Y LUGAR DE NACIMIENTO
- «Fecha de nacimiento», «F. nacimiento», «Nacido el», «Lugar de nacimiento», «Natural de» y las
  casillas día, mes y año, país, departamento y municipio bajo el título de nacimiento.
- La edad sola no es la fecha de nacimiento. El lugar o la fecha de EXPEDICIÓN de la cédula no
  son datos de nacimiento.

LO QUE NUNCA ES DATO PERSONAL AQUÍ
Nombres y apellidos, profesión, cargo, estado civil, sexo, grupo sanguíneo, nacionalidad,
estudios, instituciones, títulos obtenidos, experiencia laboral, fechas de ingreso o retiro,
fechas de firma o de expedición, tarjeta profesional, enlaces a páginas o redes, sellos, firmas
y logotipos. Tampoco las etiquetas de los campos cuando están vacíos.

CÓMO DECIDIR EN CASOS DUDOSOS
- Un campo vacío, con guiones, con «N/A» o con «no aplica» no contiene ningún dato.
- Si un número no tiene rótulo, decide por el contexto de la casilla o del renglón en que está.
- Si el mismo dato se repite en dos sitios de la página, devuélvelo las dos veces.
- No inventes, no completes ni corrijas cifras o letras que no se lean.

DÓNDE SUELEN ESTAR
- Hoja de vida del SIGEP (Formato Único de Función Pública): primera página, datos personales
  arriba; la última lleva la firma y la cédula de quien la presenta.
- Hojas de vida libres: en el encabezado, bajo el nombre, en un recuadro lateral o al final, y
  los contactos de terceros en las referencias personales, familiares o laborales.
- RUT de la DIAN: casillas de identificación y de ubicación (dirección, correo y teléfonos).
- Copia de la cédula: número al frente; fecha y lugar de nacimiento al respaldo.
- Certificados, afiliaciones y contratos: la cédula suele ir dentro de un párrafo."""
