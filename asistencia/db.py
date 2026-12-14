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
    ci               TEXT CHECK (ci IS NULL OR ci = '' OR length(ci) BETWEEN 6 AND 9),
    complemento      TEXT NOT NULL DEFAULT '' CHECK (length(complemento) <= 2),
    fecha_nacimiento TEXT NOT NULL DEFAULT '' CHECK (fecha_nacimiento = '' OR fecha_nacimiento GLOB {_FECHA_GLOB}),
    correo           TEXT CHECK (correo IS NULL OR length(correo) <= {config.MAX_CORREO}),
    telefono         TEXT CHECK (telefono IS NULL OR length(telefono) BETWEEN 7 AND 8),
    creado_en        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_estudiantes_ci_complemento
    ON estudiantes (ci, complemento) WHERE ci IS NOT NULL AND ci <> '';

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
    """Migra bases 1.0/1.1 mediante reconstrucción segura cuando el esquema antiguo
    impide aplicar la unicidad CI + complemento."""
    existentes = {fila["name"] for fila in conn.execute("PRAGMA table_info(estudiantes)")}
    fila_sql = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='estudiantes'"
    ).fetchone()
    sql = (fila_sql["sql"] if fila_sql is not None else "") or ""
    sql_mayus = sql.upper()
    indice_compatible = conn.execute(
        "SELECT sql FROM sqlite_master "
        "WHERE type='index' AND name='idx_estudiantes_ci_complemento'"
    ).fetchone()
    tiene_indice_compatible = (
        indice_compatible is not None
        and "WHERE CI IS NOT NULL AND CI <> ''" in ((indice_compatible["sql"] or "").upper())
    )
    necesita_reconstruccion = (
        "CI" not in existentes
        or "COMPLEMENTO" not in existentes
        or "UNIQUE (CI" in sql_mayus
        or "UNIQUE(CI" in sql_mayus
        or not tiene_indice_compatible
    )
    if not necesita_reconstruccion:
        return

    columnas = existentes
    filas = conn.execute(
        "SELECT * FROM estudiantes"
    ).fetchall()
    registros = []
    pares_vistos = set()
    incompatibles = []

    for fila in filas:
        codigo = str(fila["codigo"] or "").strip().upper()
        nombres = str(fila["nombres"] or "").strip()
        apellidos = str(fila["apellidos"] or "").strip()
        ci = (
            str(fila["ci"]).strip().upper()
            if "ci" in columnas and fila["ci"] is not None
            else None
        )
        complemento = str(fila["complemento"] or "").strip().upper() if "complemento" in columnas else ""

        if ci is not None and "-" in ci:
            ci, complemento = (parte.strip().upper() for parte in ci.split("-", 1))

        nacimiento = str(fila["fecha_nacimiento"] or "").strip() if "fecha_nacimiento" in columnas else ""
        correo = str(fila["correo"] or "").strip().lower() if "correo" in columnas and fila["correo"] is not None else None
        telefono = str(fila["telefono"] or "").strip() if "telefono" in columnas and fila["telefono"] is not None else None
        creado_en = str(fila["creado_en"] or "") if "creado_en" in columnas and fila["creado_en"] is not None else None

        if ci:
            par = (ci, complemento)
            if par in pares_vistos:
                incompatibles.append(f"{codigo}: CI/complemento duplicado {ci}-{complemento}" if complemento else f"{codigo}: CI duplicado {ci}")
            pares_vistos.add(par)

        registros.append((
            fila["id"], codigo, nombres, apellidos, ci, complemento, nacimiento,
            correo, telefono, creado_en,
        ))

    if incompatibles:
        detalle = "; ".join(incompatibles)
        raise sqlite3.IntegrityError(
            "Migración detenida: registros incompatibles con la unicidad "
            f"CI + complemento ({detalle})."
        )

    # SQLite solo permite cambiar foreign_keys fuera de una transacción.
    conn.commit()
    conn.execute("PRAGMA foreign_keys = OFF")
    try:
        with conn:
            conn.execute("DROP TABLE IF EXISTS estudiantes_nueva")
            conn.execute(
                """
                CREATE TABLE estudiantes_nueva (
                id               INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo           TEXT NOT NULL UNIQUE CHECK (length(trim(codigo)) > 0),
                nombres          TEXT NOT NULL CHECK (length(trim(nombres)) > 0),
                apellidos        TEXT NOT NULL CHECK (length(trim(apellidos)) > 0),
                ci               TEXT CHECK (ci IS NULL OR ci = '' OR length(ci) BETWEEN 6 AND 9),
                complemento      TEXT NOT NULL DEFAULT '' CHECK (length(complemento) <= 2),
                fecha_nacimiento TEXT NOT NULL DEFAULT '' CHECK (fecha_nacimiento = '' OR fecha_nacimiento GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
                correo           TEXT,
                telefono         TEXT,
                creado_en        TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
                )
                """
            )
            conn.executemany(
                """
                INSERT INTO estudiantes_nueva
                (id, codigo, nombres, apellidos, ci, complemento, fecha_nacimiento,
                 correo, telefono, creado_en)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, datetime('now', 'localtime')))
                """,
                registros,
            )
            conn.execute("DROP TABLE estudiantes")
            conn.execute("ALTER TABLE estudiantes_nueva RENAME TO estudiantes")
            conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS idx_estudiantes_ci_complemento "
                "ON estudiantes (ci, complemento) WHERE ci IS NOT NULL AND ci <> ''"
            )
            conn.execute("DROP INDEX IF EXISTS idx_estudiantes_ci")
    finally:
        conn.execute("PRAGMA foreign_keys = ON")


def inicializar(conn):
    """Crea las tablas si no existen (y actualiza una base antigua)."""
    tabla = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='estudiantes'"
    ).fetchone()
    if tabla is not None:
        _migrar_estudiantes(conn)
    conn.executescript(ESQUEMA)
    conn.commit()
