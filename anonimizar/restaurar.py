"""Devuelve originales a su sitio: «python -m anonimizar.restaurar TEXTO» o «--todo»."""
import sys

from anonimizar.ejecucion.bitacora import Log
from anonimizar.almacen.nube import Drive

STATE, CONTRACTS_STATE = "datos/anonimizacion", "datos/contratos"


def restore(record, drive, log):
    """Vuelve a poner el contenido original; no pisa cambios hechos después."""
    current = drive.md5(record["parent"], record["name"], record["id"])
    if current != record["md5_original"]:
        if current != record["md5_nuevo"]:
            raise RuntimeError("el archivo cambió después de anonimizarlo; no se toca")
        drive.restore(record["respaldo"], record["parent"], record["name"])
    log.write(record["id"], estado="restaurado")


def main(wanted):
    drive = Drive("gdrive_edicion")
    chosen = [(log, r) for log in (Log(STATE), Log(CONTRACTS_STATE))
              for r in log.state().values() if r["estado"] == "hecho"
              and (wanted == "--todo" or wanted.lower() in r["path"].lower())]
    for _, record in chosen[:20]:
        print(" ", record["path"])
    if not chosen or input(f"¿Restaurar {len(chosen)} originales? Escribe SI: ") != "SI":
        return print("No se cambió nada.")
    for log, record in chosen:
        try:
            restore(record, drive, log)
            print("restaurado:", record["path"])
        except Exception as error:
            print("NO restaurado:", record["path"], error)


if __name__ == "__main__":
    main(sys.argv[1])
