"""REQ-F03: consultar el historial de asistencia de un estudiante."""
from datetime import date

from . import validaciones
from .errores import ErrorNoEncontrado
from .estudiantes import obtener_por_codigo


def consultar_historial(conn, codigo, desde=None, hasta=None, hoy=None):
    """Devuelve la lista de asistencias (más reciente primero).

    desde / hasta son opcionales (inclusive) y se pasan como texto AAAA-MM-DD.
    Se rechazan fechas mal escritas, irreales, futuras o con desde > hasta.
    """
    if hoy is None:
        hoy = date.today()

    estudiante = obtener_por_codigo(conn, codigo)
    if estudiante is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    desde_obj, hasta_obj = validaciones.validar_rango_fechas(desde, hasta, hoy)

    sql = "SELECT fecha, estado, observacion FROM asistencias WHERE estudiante_id = ?"
    params = [estudiante["id"]]
    if desde_obj:
        sql += " AND fecha >= ?"
        params.append(desde_obj.isoformat())
    if hasta_obj:
        sql += " AND fecha <= ?"
        params.append(hasta_obj.isoformat())
    sql += " ORDER BY fecha DESC"

    return [dict(fila) for fila in conn.execute(sql, params).fetchall()]
