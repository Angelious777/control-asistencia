"""Acceso a la base de datos SQLite.

REQ-NF01 (integridad de datos): las reglas importantes se aplican TAMBIÉN en la base
de datos (UNIQUE, CHECK, FOREIGN KEY), no solo en el código Python.
"""
import sqlite3
from pathlib import Path

from . import config

_ESTADOS_SQL = ", ".join(f"'{e}'" for e in config.ESTADOS_VALIDOS)
_FECHA_GLOB = "'[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'"

ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS estudiantes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo           TEXT NOT NULL UNIQUE CHECK (length(trim(codigo)) > 0),
    nombres          TEXT NOT NULL CHECK (length(trim(nombres)) > 0),
    apellidos        TEXT NOT NULL CHECK (length(trim(apellidos)) > 0),
    ci               TEXT NOT NULL CHECK (length(ci) BETWEEN 6 AND 9),
    complemento      TEXT NOT NULL DEFAULT '' CHECK (length(complemento) <= 2),
    fecha_nacimiento TEXT NOT NULL CHECK (fecha_nacimiento GLOB {_FECHA_GLOB}),
    correo           TEXT CHECK (correo IS NULL OR length(correo) <= {config.MAX_CORREO}),
    telefono         TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 7 AND 8),
    creado_en        TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (ci, complemento)
);

CREATE TABLE IF NOT EXISTS asistencias (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id) ON DELETE RESTRICT,
    fecha         TEXT NOT NULL CHECK (fecha GLOB {_FECHA_GLOB}),
    estado        TEXT NOT NULL CHECK (estado IN ({_ESTADOS_SQL})),
    observacion   TEXT NOT NULL DEFAULT '' CHECK (length(observacion) <= {config.MAX_OBSERVACION}),
    registrado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (estudiante_id, fecha)
);

CREATE INDEX IF NOT EXISTS idx_asistencias_estudiante_fecha
    ON asistencias (estudiante_id, fecha);
"""

# Columnas agregadas después de la versión 1.0 (para bases de datos antiguas).
_COLUMNAS_NUEVAS = {
    "ci": "TEXT",
    "complemento": "TEXT NOT NULL DEFAULT ''",
    "fecha_nacimiento": "TEXT",
    "correo": "TEXT",
    "telefono": "TEXT",
}


def conectar(ruta=None):
    """Abre una conexión con claves foráneas activadas."""
    ruta = ruta or config.DB_PATH
    if ruta != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(ruta, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if ruta != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")  # lecturas y escrituras concurrentes
    return conn


def _migrar_estudiantes(conn):
    """Agrega las columnas nuevas si la tabla viene de una versión anterior."""
    existentes = {fila["name"] for fila in conn.execute("PRAGMA table_info(estudiantes)")}
    for nombre, definicion in _COLUMNAS_NUEVAS.items():
        if nombre not in existentes:
            conn.execute(f"ALTER TABLE estudiantes ADD COLUMN {nombre} {definicion}")
    # La versión 1.1 guardaba el complemento dentro del CI ("1234567-1A"): se separa.
    conn.execute(
        "UPDATE estudiantes SET complemento = substr(ci, instr(ci, '-') + 1), "
        "ci = substr(ci, 1, instr(ci, '-') - 1) WHERE ci LIKE '%-%'"
    )
    conn.execute("DROP INDEX IF EXISTS idx_estudiantes_ci")
    conn.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_estudiantes_ci_complemento "
        "ON estudiantes (ci, complemento)"
    )


def inicializar(conn):
    """Crea las tablas si no existen (y actualiza una base antigua)."""
    conn.executescript(ESQUEMA)
    _migrar_estudiantes(conn)
    conn.commit()
