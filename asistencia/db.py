"""Acceso a la base de datos SQLite.

RNF1 (integridad de datos): las reglas importantes se aplican TAMBIÉN en la base
de datos (UNIQUE, CHECK, FOREIGN KEY), no solo en el código Python.
"""
import sqlite3
from pathlib import Path

from . import config

_ESTADOS_SQL = ", ".join(f"'{e}'" for e in config.ESTADOS_VALIDOS)

ESQUEMA = f"""
CREATE TABLE IF NOT EXISTS estudiantes (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo    TEXT NOT NULL UNIQUE CHECK (length(trim(codigo)) > 0),
    nombres   TEXT NOT NULL CHECK (length(trim(nombres)) > 0),
    apellidos TEXT NOT NULL CHECK (length(trim(apellidos)) > 0),
    creado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE TABLE IF NOT EXISTS asistencias (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id) ON DELETE RESTRICT,
    fecha         TEXT NOT NULL
                  CHECK (fecha GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    estado        TEXT NOT NULL CHECK (estado IN ({_ESTADOS_SQL})),
    observacion   TEXT NOT NULL DEFAULT '',
    registrado_en TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    UNIQUE (estudiante_id, fecha)
);

CREATE INDEX IF NOT EXISTS idx_asistencias_estudiante_fecha
    ON asistencias (estudiante_id, fecha);
"""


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


def inicializar(conn):
    """Crea las tablas si no existen."""
    conn.executescript(ESQUEMA)
    conn.commit()
