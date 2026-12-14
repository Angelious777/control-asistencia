"""RF1: registrar estudiantes."""
import sqlite3

from .errores import ErrorValidacion


def normalizar_codigo(codigo):
    """Quita espacios y pasa a mayúsculas. Acepta None."""
    return (codigo or "").strip().upper()


def registrar_estudiante(conn, codigo, nombres, apellidos):
    """Registra un estudiante nuevo y devuelve sus datos."""
    codigo = normalizar_codigo(codigo)
    nombres = " ".join((nombres or "").split())
    apellidos = " ".join((apellidos or "").split())

    if not codigo or not nombres or not apellidos:
        raise ErrorValidacion("Código, nombres y apellidos son obligatorios.")

    try:
        with conn:  # transacción: o se guarda todo o nada (RNF1)
            cur = conn.execute(
                "INSERT INTO estudiantes (codigo, nombres, apellidos) VALUES (?, ?, ?)",
                (codigo, nombres, apellidos),
            )
    except sqlite3.IntegrityError:
        raise ErrorValidacion(f"Ya existe un estudiante con el código {codigo}.")

    return {"id": cur.lastrowid, "codigo": codigo, "nombres": nombres, "apellidos": apellidos}


def obtener_por_codigo(conn, codigo):
    """Devuelve la fila del estudiante o None si no existe."""
    return conn.execute(
        "SELECT id, codigo, nombres, apellidos FROM estudiantes WHERE codigo = ?",
        (normalizar_codigo(codigo),),
    ).fetchone()


def listar_estudiantes(conn):
    """Lista todos los estudiantes ordenados por apellidos."""
    return conn.execute(
        "SELECT id, codigo, nombres, apellidos FROM estudiantes ORDER BY apellidos, nombres"
    ).fetchall()
