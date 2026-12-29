"""Cuánto falta."""
import time


def remaining(start, done, total):
    """Cálculo al ritmo que se lleva; los zip grandes lo mueven."""
    left = (time.time() - start) / done * (total - done)
    end = time.strftime("%H:%M", time.localtime(time.time() + left))
    return f"faltan {int(left // 3600)} h {int(left % 3600 // 60)} min, termina ~{end}"
