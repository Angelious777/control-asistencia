"""REQ-F02: registrar asistencia.   *** MÓDULO 1 para el análisis de McCabe ***

Funciones del módulo:
  - validar_datos_asistencia(codigo, fecha, estado, observacion, hoy)
  - registrar_asistencia(conn, codigo, fecha, estado, observacion, sobrescribir, hoy)

Las validaciones de texto y de formato de fecha se delegan en validaciones.py
(se cuentan como una llamada); las reglas propias de la asistencia están aquí.
"""
from datetime import date

from . import config, validaciones
from .errores import ErrorNoEncontrado, ErrorValidacion
from .estudiantes import obtener_por_codigo


def validar_datos_asistencia(codigo, fecha, estado, observacion, hoy):
    """Valida y normaliza los datos. Devuelve (codigo, fecha_iso, estado, observacion)."""
    codigo = validaciones.validar_codigo(codigo)

    estado = str(estado or "").strip().upper()
    if estado not in config.ESTADOS_VALIDOS:
        raise ErrorValidacion(
            "Estado: debe ser uno de " + ", ".join(config.ESTADOS_VALIDOS) + "."
        )

    fecha_obj = validaciones.validar_fecha(
        fecha, "Fecha", hoy, config.FECHA_MINIMA_ASISTENCIA)
    if fecha_obj.weekday() not in config.HORARIO_ACADEMICO["dias"]:
        raise ErrorValidacion("Fecha: ese día no es un día académico (no se registra asistencia).")

    observacion = validaciones.validar_observacion(observacion)
    return codigo, fecha_obj.isoformat(), estado, observacion


def registrar_asistencia(conn, codigo, fecha, estado, observacion="",
                         sobrescribir=False, hoy=None):
    """Registra la asistencia de un estudiante en una fecha.

    - Si ya existe un registro para ese estudiante y fecha: error, salvo que
      sobrescribir=True (entonces se actualiza).
    - Devuelve un diccionario con el resultado y la acción realizada.
    """
    if hoy is None:
        hoy = date.today()

    codigo, fecha_iso, estado, observacion = validar_datos_asistencia(
        codigo, fecha, estado, observacion, hoy)

    estudiante = obtener_por_codigo(conn, codigo)
    if estudiante is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    nacimiento = estudiante["fecha_nacimiento"]
    if nacimiento is not None and fecha_iso < nacimiento:
        raise ErrorValidacion("Fecha: es anterior al nacimiento del estudiante.")

    existente = conn.execute(
        "SELECT id FROM asistencias WHERE estudiante_id = ? AND fecha = ?",
        (estudiante["id"], fecha_iso),
    ).fetchone()

    if existente is None:
        accion = "creada"
        with conn:  # transacción (REQ-NF01)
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
