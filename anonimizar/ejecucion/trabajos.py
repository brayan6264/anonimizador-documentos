"""Las dos anonimizaciones: cada una elige sus archivos, los convierte y lleva su bitácora."""
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from anonimizar.comun.zips import list_zips

from anonimizar.documentos import contrato
from anonimizar.documentos.formatos import process
from anonimizar.ia.finder import Finder
from anonimizar.almacen.nube import BACKUP, CONTRACTS_BACKUP
from anonimizar.restaurar import CONTRACTS_STATE, STATE
from anonimizar.almacen.seleccion import archives, contract_tasks, tasks

LISTING = Path("datos") / "anonimizacion-listado.json"


def listing_of(drive):
    """Leer Drive tarda; la lectura sirve durante 12 horas."""
    if LISTING.exists() and time.time() - LISTING.stat().st_mtime < 12 * 3600:
        return json.loads(LISTING.read_text())
    print("Leyendo la carpeta de Drive (cerca de 10 minutos)...", flush=True)
    found = drive.listing()
    LISTING.write_text(json.dumps(found))
    return found


def cv_tasks(drive):
    listing = listing_of(drive)
    zips = archives(listing)
    print(f"Revisando qué traen {len(zips)} comprimidos...", flush=True)

    def read(file_id):
        try:
            return drive.read(file_id)
        except RuntimeError:
            return None
    return tasks(listing, list_zips(zips, get=read))


def all_contracts(drive):
    return contract_tasks(listing_of(drive))


def no_ai():
    """El correo del contratista se ubica por su sitio en la firma."""


@dataclass(frozen=True)
class Job:
    state: str
    report: str
    plan: Callable  # (drive) -> archivos por hacer
    ai: Callable
    convert: Callable
    backup: str  # carpeta de Drive donde queda el original


CVS = Job(STATE, "salida/Informe de anonimizacion", cv_tasks, Finder, process, BACKUP)
CONTRACTS = Job(CONTRACTS_STATE, "salida/Informe de contratos",
                all_contracts, no_ai, contrato.process, CONTRACTS_BACKUP)
