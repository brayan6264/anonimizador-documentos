"""Carpetas de mentira: las pruebas no tocan Drive."""
import os

os.environ.update(DRIVE_RAIZ="raiz", DRIVE_RESPALDO_HV="respaldo-hv",
                  DRIVE_RESPALDO_CONTRATOS="respaldo-contratos")
