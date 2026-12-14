"""RF1: registrar estudiantes.   RF5: modificar datos de un estudiante."""
import sqlite3
from datetime import date

from . import validaciones
from .errores import ErrorNoEncontrado, ErrorValidacion

COLUMNAS = "id, codigo, nombres, apellidos, ci, fecha_nacimiento, correo, telefono"


def normalizar_codigo(codigo):
    """Quita espacios y pasa a mayúsculas (para BUSCAR; no valida). Acepta None."""
    return str(codigo or "").strip().upper()


def validar_datos_estudiante(codigo, nombres, apellidos, ci, fecha_nacimiento,
                             correo, telefono, hoy):
    """Valida todos los campos y devuelve un diccionario con los datos limpios."""
    return {
        "codigo": validaciones.validar_codigo(codigo),
        "nombres": validaciones.validar_nombre(nombres, "Nombres"),
        "apellidos": validaciones.validar_nombre(apellidos, "Apellidos"),
        "ci": validaciones.validar_ci(ci),
        "fecha_nacimiento": validaciones.validar_fecha_nacimiento(fecha_nacimiento, hoy).isoformat(),
        "correo": validaciones.validar_correo(correo),
        "telefono": validaciones.validar_telefono(telefono),
    }


def _verificar_duplicados(conn, datos, id_actual=None):
    """Rechaza código o CI que ya pertenecen a OTRO estudiante."""
    for campo, etiqueta in (("codigo", "Código"), ("ci", "CI")):
        fila = conn.execute(
            f"SELECT id FROM estudiantes WHERE {campo} = ?", (datos[campo],)
        ).fetchone()
        if fila is not None and fila["id"] != id_actual:
            raise ErrorValidacion(f"{etiqueta}: ya existe un estudiante con {etiqueta} {datos[campo]}.")


def registrar_estudiante(conn, codigo, nombres, apellidos, ci, fecha_nacimiento,
                         correo="", telefono="", hoy=None):
    """Registra un estudiante nuevo y devuelve sus datos."""
    if hoy is None:
        hoy = date.today()
    datos = validar_datos_estudiante(codigo, nombres, apellidos, ci, fecha_nacimiento,
                                     correo, telefono, hoy)
    _verificar_duplicados(conn, datos)

    try:
        with conn:  # transacción: o se guarda todo o nada (RNF1)
            cur = conn.execute(
                "INSERT INTO estudiantes (codigo, nombres, apellidos, ci, fecha_nacimiento, "
                "correo, telefono) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (datos["codigo"], datos["nombres"], datos["apellidos"], datos["ci"],
                 datos["fecha_nacimiento"], datos["correo"] or None, datos["telefono"] or None),
            )
    except sqlite3.IntegrityError:
        raise ErrorValidacion("No se pudo guardar: código o CI duplicado.")

    datos["id"] = cur.lastrowid
    return datos


def actualizar_estudiante(conn, codigo, nombres, apellidos, ci, fecha_nacimiento,
                          correo="", telefono="", hoy=None):
    """RF5: corrige los datos de un estudiante existente. El código no se cambia."""
    if hoy is None:
        hoy = date.today()
    actual = obtener_por_codigo(conn, codigo)
    if actual is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    datos = validar_datos_estudiante(actual["codigo"], nombres, apellidos, ci,
                                     fecha_nacimiento, correo, telefono, hoy)
    _verificar_duplicados(conn, datos, id_actual=actual["id"])

    try:
        with conn:
            conn.execute(
                "UPDATE estudiantes SET nombres = ?, apellidos = ?, ci = ?, "
                "fecha_nacimiento = ?, correo = ?, telefono = ? WHERE id = ?",
                (datos["nombres"], datos["apellidos"], datos["ci"], datos["fecha_nacimiento"],
                 datos["correo"] or None, datos["telefono"] or None, actual["id"]),
            )
    except sqlite3.IntegrityError:
        raise ErrorValidacion("No se pudo guardar: CI duplicado.")

    datos["id"] = actual["id"]
    return datos


def obtener_por_codigo(conn, codigo):
    """Devuelve la fila del estudiante o None si no existe."""
    return conn.execute(
        f"SELECT {COLUMNAS} FROM estudiantes WHERE codigo = ?",
        (normalizar_codigo(codigo),),
    ).fetchone()


def listar_estudiantes(conn):
    """Lista todos los estudiantes ordenados por apellidos."""
    return conn.execute(
        f"SELECT {COLUMNAS} FROM estudiantes ORDER BY apellidos, nombres"
    ).fetchall()
