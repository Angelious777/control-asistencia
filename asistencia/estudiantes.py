"""REQ-F01: registrar estudiantes.   REQ-F05: modificar datos de un estudiante."""
import sqlite3
from datetime import date

from . import validaciones
from .errores import ErrorNoEncontrado, ErrorValidacion

COLUMNAS = "id, codigo, nombres, apellidos, ci, complemento, fecha_nacimiento, correo, telefono"


def normalizar_codigo(codigo):
    """Quita espacios y pasa a mayúsculas (para BUSCAR; no valida). Acepta None."""
    return str(codigo or "").strip().upper()


def ci_completo(est):
    """CI junto a su complemento, ej. '1234567-1A'. Devuelve '-' si no tiene CI."""
    if est["ci"] is None:
        return "-"
    if est["complemento"]:
        return f"{est['ci']}-{est['complemento']}"
    return est["ci"]


def validar_datos_estudiante(codigo, nombres, apellidos, ci, complemento,
                             fecha_nacimiento, correo, telefono, hoy):
    """Valida todos los campos y devuelve un diccionario con los datos limpios."""
    return {
        "codigo": validaciones.validar_codigo(codigo),
        "nombres": validaciones.validar_nombre(nombres, "Nombres"),
        "apellidos": validaciones.validar_nombre(apellidos, "Apellidos"),
        "ci": validaciones.validar_ci(ci),
        "complemento": validaciones.validar_complemento(complemento),
        "fecha_nacimiento": validaciones.validar_fecha_nacimiento(fecha_nacimiento, hoy).isoformat(),
        "correo": validaciones.validar_correo(correo),
        "telefono": validaciones.validar_telefono(telefono),
    }


def _verificar_duplicados(conn, datos, id_actual=None):
    """Rechaza un código, o un CI con el mismo complemento, que ya es de OTRO estudiante."""
    fila = conn.execute(
        "SELECT id FROM estudiantes WHERE codigo = ?", (datos["codigo"],)
    ).fetchone()
    if fila is not None and fila["id"] != id_actual:
        raise ErrorValidacion(f"Código: ya existe un estudiante con el código {datos['codigo']}.")

    fila = conn.execute(
        "SELECT id FROM estudiantes WHERE ci = ? AND complemento = ?",
        (datos["ci"], datos["complemento"]),
    ).fetchone()
    if fila is not None and fila["id"] != id_actual:
        raise ErrorValidacion("CI: ya existe un estudiante con ese CI y complemento.")


def registrar_estudiante(conn, codigo, nombres, apellidos, ci, fecha_nacimiento,
                         correo="", telefono="", complemento="", hoy=None):
    """Registra un estudiante nuevo y devuelve sus datos."""
    if hoy is None:
        hoy = date.today()
    datos = validar_datos_estudiante(codigo, nombres, apellidos, ci, complemento,
                                     fecha_nacimiento, correo, telefono, hoy)
    _verificar_duplicados(conn, datos)

    try:
        with conn:  # transacción: o se guarda todo o nada (REQ-NF01)
            cur = conn.execute(
                "INSERT INTO estudiantes (codigo, nombres, apellidos, ci, complemento, "
                "fecha_nacimiento, correo, telefono) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (datos["codigo"], datos["nombres"], datos["apellidos"], datos["ci"],
                 datos["complemento"], datos["fecha_nacimiento"],
                 datos["correo"] or None, datos["telefono"] or None),
            )
    except sqlite3.IntegrityError:
        raise ErrorValidacion("No se pudo guardar: código o CI duplicado.")

    datos["id"] = cur.lastrowid
    return datos


def actualizar_estudiante(conn, codigo, nombres, apellidos, ci, fecha_nacimiento,
                          correo="", telefono="", complemento="", hoy=None):
    """REQ-F05: corrige los datos de un estudiante existente. El código no se cambia."""
    if hoy is None:
        hoy = date.today()
    actual = obtener_por_codigo(conn, codigo)
    if actual is None:
        raise ErrorNoEncontrado(f"No existe el estudiante con código {codigo}.")

    datos = validar_datos_estudiante(actual["codigo"], nombres, apellidos, ci, complemento,
                                     fecha_nacimiento, correo, telefono, hoy)
    _verificar_duplicados(conn, datos, id_actual=actual["id"])

    try:
        with conn:
            conn.execute(
                "UPDATE estudiantes SET nombres = ?, apellidos = ?, ci = ?, complemento = ?, "
                "fecha_nacimiento = ?, correo = ?, telefono = ? WHERE id = ?",
                (datos["nombres"], datos["apellidos"], datos["ci"], datos["complemento"],
                 datos["fecha_nacimiento"], datos["correo"] or None,
                 datos["telefono"] or None, actual["id"]),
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
