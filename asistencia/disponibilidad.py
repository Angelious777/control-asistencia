"""REQ-NF02: disponibilidad del sistema durante las horas académicas.

- en_horario_academico(): dice si "ahora" cae dentro del horario definido en config.
- verificar_salud(): comprueba que la app y la base de datos responden.
  Se expone en la ruta web /salud para que un monitor externo la consulte.
"""
import sqlite3
from datetime import datetime

from . import config


def en_horario_academico(ahora=None):
    if ahora is None:
        ahora = datetime.now()
    horario = config.HORARIO_ACADEMICO
    if ahora.weekday() not in horario["dias"]:
        return False
    return horario["inicio"] <= ahora.time() <= horario["fin"]


def verificar_salud(conn, ahora=None):
    if ahora is None:
        ahora = datetime.now()
    try:
        conn.execute("SELECT 1").fetchone()
        estado, bd_ok = "ok", True
    except sqlite3.Error:
        estado, bd_ok = "error", False
    return {
        "estado": estado,
        "base_datos": bd_ok,
        "horario_academico": en_horario_academico(ahora),
        "hora_servidor": ahora.isoformat(timespec="seconds"),
    }
