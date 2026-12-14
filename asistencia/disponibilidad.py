"""REQ-NF02: disponibilidad técnica separada de las reglas académicas."""
import sqlite3
import time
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
    """Comprueba aplicación y SQLite sin bloquear el acceso por horario."""
    if ahora is None:
        ahora = datetime.now()
    inicio = time.perf_counter()
    try:
        conn.execute("SELECT 1").fetchone()
        base_datos_ok = True
        error_bd = None
    except sqlite3.Error as exc:
        base_datos_ok = False
        error_bd = str(exc)
    tiempo_respuesta = round((time.perf_counter() - inicio) * 1000, 3)
    aplicacion_ok = True
    estado = "ok" if aplicacion_ok and base_datos_ok else "error"
    return {
        "estado": estado,
        "aplicacion": aplicacion_ok,
        "base_datos": base_datos_ok,
        "tiempo_respuesta_ms": tiempo_respuesta,
        "error": error_bd,
        "horario_academico": en_horario_academico(ahora),
        "hora_servidor": ahora.isoformat(timespec="seconds"),
    }
