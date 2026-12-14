"""RF2: registrar asistencia.   *** MÓDULO 1 para el análisis de McCabe ***

Funciones del módulo:
  - validar_datos_asistencia(codigo, fecha, estado, hoy)
  - registrar_asistencia(conn, codigo, fecha, estado, observacion, sobrescribir, hoy)

Se mantiene el flujo con decisiones explícitas (if / try-except) para que el
grafo de flujo de control sea fácil de dibujar.
"""
from datetime import date

from . import config
from .errores import ErrorNoEncontrado, ErrorValidacion
from .estudiantes import normalizar_codigo, obtener_por_codigo


def validar_datos_asistencia(codigo, fecha, estado, hoy):
    """Valida y normaliza los datos. Devuelve (codigo, fecha_iso, estado)."""
    codigo = normalizar_codigo(codigo)
    if not codigo:
        raise ErrorValidacion("El código del estudiante es obligatorio.")

    estado = (estado or "").strip().upper()
    if estado not in config.ESTADOS_VALIDOS:
        raise ErrorValidacion(
            "Estado inválido. Use: " + ", ".join(config.ESTADOS_VALIDOS) + "."
        )

    try:
        fecha_obj = date.fromisoformat(fecha)
    except (TypeError, ValueError):
        raise ErrorValidacion("La fecha debe tener formato AAAA-MM-DD.")

    if fecha_obj > hoy:
        raise ErrorValidacion("No se puede registrar asistencia en una fecha futura.")

    return codigo, fecha_obj.isoformat(), estado


def registrar_asistencia(conn, codigo, fecha, estado, observacion="",
                         sobrescribir=False, hoy=None):
    """Registra la asistencia de un estudiante en una fecha.

    - Si ya existe un registro para ese estudiante y fecha: error, salvo que
      sobrescribir=True (entonces se actualiza).
    - Devuelve un diccionario con el resultado y la acción realizada.
    """
    if hoy is None:
        hoy = date.today()

    codigo, fecha_iso, estado = validar_datos_asistencia(codigo, fecha, estado, hoy)

    estudiante = obtener_por_codigo(conn, codigo)
    if estudiante is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    observacion = (observacion or "").strip()[:200]

    existente = conn.execute(
        "SELECT id FROM asistencias WHERE estudiante_id = ? AND fecha = ?",
        (estudiante["id"], fecha_iso),
    ).fetchone()

    if existente is None:
        accion = "creada"
        with conn:  # transacción (RNF1)
            conn.execute(
                "INSERT INTO asistencias (estudiante_id, fecha, estado, observacion) "
                "VALUES (?, ?, ?, ?)",
                (estudiante["id"], fecha_iso, estado, observacion),
            )
    elif sobrescribir:
        accion = "actualizada"
        with conn:
            conn.execute(
                "UPDATE asistencias SET estado = ?, observacion = ?, "
                "registrado_en = datetime('now', 'localtime') WHERE id = ?",
                (estado, observacion, existente["id"]),
            )
    else:
        raise ErrorValidacion(
            f"Ya hay asistencia registrada para {codigo} el {fecha_iso}."
        )

    return {"codigo": codigo, "fecha": fecha_iso, "estado": estado, "accion": accion}
