"""Los archivos de un comprimido, varios a la vez («MIEMBROS» procesos; PyMuPDF no usa hilos)."""
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

from anonimizar.comun.archives import read_member

LARGEST_MEMBER = 500_000_000  # una hoja de vida escaneada pasa de 30 MB
_ai = None  # la IA de cada proceso hijo: su cliente no se puede pasar entre procesos


def _start(factory):
    global _ai
    _ai = factory() if factory else None


def _convert(name, inner, ai, convert):
    """(resultado, None) o (None, por qué quedó sin tapar)."""
    try:
        return convert(name, inner, ai), None
    except Exception as error:
        return None, f"{type(error).__name__}: {error}"[:150]


def _child(name, inner, convert):
    before = _ai.cost() if _ai else 0
    done = _convert(name, inner, _ai, convert)
    return done, (_ai.cost() if _ai else 0) - before


def _read(data, member):
    try:
        inner = read_member(data, member, LARGEST_MEMBER)
        return inner, None if inner is not None else "demasiado grande"
    except Exception as error:
        return None, f"{type(error).__name__}: {error}"[:150]


def _short(member):
    return member.rsplit("/", 1)[-1]


def _one_by_one(data, members, ai, convert):
    for member in members:
        inner, failed = _read(data, member)
        yield (None, failed) if failed else _convert(_short(member), inner, ai, convert)


def _together(label, data, members, ai, convert, workers):
    done, queued, spent = {}, {}, 0.0
    start = (type(ai) if ai else None,)
    with ProcessPoolExecutor(workers, initializer=_start, initargs=start) as pool:
        for member in members:
            inner, failed = _read(data, member)
            if failed:
                done[member] = None, failed
            else:
                queued[pool.submit(_child, _short(member), inner, convert)] = member
        for future in as_completed(queued):
            done[queued[future]], cost = future.result()
            spent += cost
            failed = done[queued[future]][1]
            print(f"  {label}: {len(done)}/{len(members)} {_short(queued[future])}"
                  f"{' SIN TAPAR: ' + failed if failed else ''} (IA ${spent:.2f})", flush=True)
    return [done[member] for member in members]


def results(label, data, members, ai, convert):
    """(resultado, por qué falló) de cada archivo, en el orden pedido."""
    workers = int(os.environ.get("MIEMBROS", 1))
    if workers > 1:
        return _together(label, data, members, ai, convert, workers)
    return _one_by_one(data, members, ai, convert)
