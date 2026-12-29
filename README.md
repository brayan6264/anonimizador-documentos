# Anonimizador de documentos

Tapa datos personales en documentos guardados en Google Drive y conserva el original en una carpeta aparte. Hace dos trabajos:

- **Hojas de vida** (archivos cuyo nombre lo dice): dirección, teléfonos, correos, fecha y lugar de nacimiento y número de cédula.
- **Contratos de prestación de servicios de ejecución personal** de las carpetas «Matriz 2»: solo el correo del contratista.

El archivo anonimizado se escribe sobre el mismo de Drive, así que conserva su ID y sus enlaces.

> Antes de la primera corrida real: las carpetas de respaldo guardan los originales sin tapar. En Drive deben tener el acceso general en **Restringido**. Pruebe primero con `--simular`.

## Instalación

Necesita Python 3.12 o 3.13 y [rclone](https://rclone.org/install/).

Para leer páginas escaneadas:

- macOS usa el OCR de Apple. Instale las herramientas de línea de comandos con `xcode-select --install`.
- Linux usa Tesseract: `tesseract-ocr`, `tesseract-ocr-spa`, `tesseract-ocr-eng` y `libarchive-tools`. El `Dockerfile` ya los incluye.

```bash
python3 -m venv .venv
```

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
cp .env.example .env
```

En `.env` complete:

| Variable | Para qué |
|---|---|
| `DRIVE_RAIZ` | ID de la carpeta con los documentos. |
| `DRIVE_RESPALDO_HV` | ID de la carpeta privada para los originales de hojas de vida. |
| `DRIVE_RESPALDO_CONTRATOS` | ID de la carpeta privada para los originales de contratos. |
| `OPENAI_API_KEY` | Solo para hojas de vida. Los contratos no usan IA. |
| `OPENAI_MODEL` | Opcional. Por defecto `gpt-5.6-luna`. |

Autorice Drive una sola vez, con dos conexiones: una de solo lectura para las pruebas y otra para escribir.

```bash
rclone config create gdrive drive scope drive.readonly
```

```bash
rclone config create gdrive_edicion drive scope drive
```

Para muchos archivos conviene usar un [client_id propio](https://rclone.org/drive/#making-your-own-client-id). El compartido de rclone se queda sin cupo.

## Si ya venía anonimizando desde otra carpeta

Copie a este repositorio la carpeta `datos/` de la instalación anterior antes de correr nada. Sin la bitácora, el programa trata todos los archivos como nuevos: vuelve a pagar la IA y puede reemplazar un original guardado en el respaldo por la versión ya anonimizada.

## Ejecución

Los ejemplos usan `PY` en lugar de `.venv/bin/python`.

| Necesito | Comando |
|---|---|
| Probar sin tocar Drive | `PY -m anonimizar.correr --simular --limite 5` |
| Probar de verdad con pocos | `PY -m anonimizar.correr --limite 5` |
| Todas las hojas de vida | `PY -m anonimizar.correr` |
| Todos los contratos | `PY -m anonimizar.correr --contratos` |
| Rehacer el informe | `PY -m anonimizar.informe` (contratos: agregue `--contratos`) |
| Restaurar un original | `PY -m anonimizar.restaurar "parte del nombre o carpeta"` |
| Restaurar todo | `PY -m anonimizar.restaurar --todo` |

`--hilos N` cambia cuántos archivos se procesan a la vez (4 por defecto). Con la variable `MIEMBROS=6` se procesan además varios archivos de un mismo `.zip` en paralelo.

Si una corrida se corta, lance el mismo comando: salta lo que ya hizo. En un Mac, anteponga `caffeinate -i` para que no se duerma y deje la tapa abierta.

`--simular` no sube nada, pero en hojas de vida sí llama a la IA, y eso cuesta.

### Lo que queda pendiente

```bash
.venv/bin/python -m anonimizar.pendientes gemelas
```

| Caso | Cuándo usarlo |
|---|---|
| `gemelas` | El informe dice «hay otro con el mismo nombre en la misma carpeta». Suelen ser dos carpetas con el mismo nombre. |
| `errores` | Fallos por memoria, conexión o tiempo. Se reintentan de a uno. |
| `nuevas` | Archivos subidos después de la primera lectura. |

`pendientes` trabaja con las hojas de vida. La lista de Drive se guarda 12 horas; para que vea archivos recién subidos, borre `datos/anonimizacion-listado.json`.

### En un servidor con Docker

Copie el repositorio al servidor, con su `.env` y el archivo de configuración de rclone en `secretos/rclone.conf` (lo encuentra con `rclone config file`).

```bash
docker build -t anonimizar .
```

```bash
docker run -d --name anonimizar --memory 6g --cpus 3 -v "$PWD":/work anonimizar python -m anonimizar.correr --hilos 3
```

```bash
docker logs --tail 3 anonimizar
```

No corra en el servidor y en su equipo a la vez: cada uno llevaría su propia bitácora.

## Dónde queda cada cosa

- `salida/Informe de anonimizacion.xlsx` y `salida/Informe de contratos.xlsx`: un renglón por archivo, con estado, lo que hay que revisar y enlaces al documento y a su original. Comparta estos informes solo con quien pueda ver los originales.
- `datos/anonimizacion/bitacora.jsonl` y `datos/contratos/bitacora.jsonl`: el registro de lo hecho. **No las borre**; de ellas salen el informe, la restauración y el saber qué falta.

| Estado en el informe | Significado |
|---|---|
| Anonimizado | Se tapó y se verificó en Drive. |
| Sin cambios | No había qué tapar o no era el tipo de documento. |
| Revisar a mano | No se procesó; el detalle dice por qué. |
| Falló (no se cambió) | Error. El archivo sigue igual. |
| Interrumpido | Se cortó al reemplazar. Se reintenta en la próxima corrida. |

## Cómo funciona

1. Lee la lista de archivos de Drive y elige los que corresponden (`almacen/seleccion.py`).
2. De cada página toma las palabras con su posición: del texto del PDF o, si es un escaneo, con OCR (`lectura/words.py`).
3. En hojas de vida, la IA dice qué datos son personales; en los escaneos además mira la imagen. Los formatos conocidos (SIGEP, UdeA) tienen sus campos fijos.
4. Borra ese contenido del PDF, no solo lo cubre (`documentos/proceso.py`). En `.docx` reemplaza los caracteres.
5. Copia el original al respaldo, comprueba la copia, escribe sobre el archivo y compara la huella (`ejecucion/tarea.py`).

## Organización

```
anonimizar/
  correr.py informe.py restaurar.py pendientes.py   comandos
  config.py        lee el .env
  almacen/         operaciones en Drive y selección de archivos
  lectura/         texto, OCR y ubicación de los datos
  documentos/      cómo se tapa cada formato (PDF, Word, imagen, zip, contrato)
  ia/              llamadas a OpenAI y reglas que se le dan
  ejecucion/       bitácora, trabajo por archivo y paralelismo
  comun/           comprimidos y texto
tests/
datos/  salida/  secretos/   se crean al usar; no se suben
```

## Cómo hacer cambios

| Quiero cambiar | Archivo |
|---|---|
| Qué se considera hoja de vida o contrato | `almacen/seleccion.py` |
| Qué datos tapa la IA | `ia/finder.py`, `ia/vista.py`, `ia/guia.py` |
| Patrones de correo, teléfono o cédula | `lectura/datos.py` |
| Un formato con campos fijos | `lectura/formato.py`, `lectura/udea.py` |
| Cómo se ubica el correo en un contrato | `documentos/contrato.py` |
| Columnas y textos del informe | `informe.py` |

Las pruebas no usan Drive ni OpenAI:

```bash
.venv/bin/python -m pytest -q
```

## Límites

- No procesa `.doc` antiguo: guárdelo como `.docx` o PDF.
- En Word no tapa lo que está dentro de una imagen (una cédula escaneada, por ejemplo). El informe lo marca para revisar.
- Si el OCR no alcanza a leer una página, la mira solo la IA, con menos precisión. Queda marcada.
- No abre comprimidos de más de 2 GB ni vuelve a armar `.rar` o `.7z`.
- Si el Drive del dueño de un archivo está lleno, no se puede guardar.
- Al modificar un contrato firmado con Adobe Sign, la firma digital deja de validar.
- Drive conserva la versión anterior en el historial: quien pueda editar el archivo puede recuperarla.
- Revise una muestra antes de entregar. La detección no es infalible.
