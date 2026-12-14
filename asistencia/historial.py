"""RF3: consultar el historial de asistencia de un estudiante."""
from datetime import date

from .errores import ErrorNoEncontrado, ErrorValidacion
from .estudiantes import obtener_por_codigo


def _fecha_opcional(valor, nombre):
    """Convierte 'AAAA-MM-DD' a date. Vacío o None -> None."""
    if valor is None or str(valor).strip() == "":
        return None
    try:
        return date.fromisoformat(str(valor).strip())
    except ValueError:
        raise ErrorValidacion(f"La fecha '{nombre}' debe tener formato AAAA-MM-DD.")


def consultar_historial(conn, codigo, desde=None, hasta=None):
    """Devuelve la lista de asistencias (más reciente primero).

    desde / hasta son opcionales (inclusive) y se pasan como texto AAAA-MM-DD.
    """
    estudiante = obtener_por_codigo(conn, codigo)
    if estudiante is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    desde_obj = _fecha_opcional(desde, "desde")
    hasta_obj = _fecha_opcional(hasta, "hasta")
    if desde_obj and hasta_obj and desde_obj > hasta_obj:
        raise ErrorValidacion("La fecha 'desde' no puede ser posterior a 'hasta'.")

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
