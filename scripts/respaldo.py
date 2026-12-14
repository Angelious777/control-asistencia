"""Crea una copia de seguridad de la base de datos (apoya REQ-NF01 y REQ-NF02).

Uso:  python scripts/respaldo.py
Se puede programar (cron / Programador de tareas) fuera del horario académico.
"""
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asistencia import config  # noqa: E402


def main():
    origen = Path(config.DB_PATH)
    if not origen.exists():
        print(f"No existe la base de datos: {origen}")
        return 1
    carpeta = origen.parent / "respaldos"
    carpeta.mkdir(exist_ok=True)
    destino = carpeta / f"asistencia-{datetime.now():%Y%m%d-%H%M%S}.db"

    with closing(sqlite3.connect(origen)) as src, closing(sqlite3.connect(destino)) as dst:
        src.backup(dst)  # copia consistente aunque el sistema esté en uso
    print(f"Respaldo creado: {destino}")
    return 0


def restaurar(respaldo, destino=None):
    """Restaura una copia SQLite creando antes una copia de seguridad de seguridad.
    La operación valida que la fuente sea una base SQLite utilizable."""
    origen = Path(respaldo)
    destino = Path(destino or config.DB_PATH)
    if not origen.is_file():
        raise FileNotFoundError(f"No existe el respaldo: {origen}")

    with closing(sqlite3.connect(str(origen))) as copia:
        integridad = copia.execute("PRAGMA integrity_check").fetchone()[0]
        if integridad != "ok":
            raise sqlite3.DatabaseError(f"El respaldo no es válido: {integridad}")

    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        seguro = destino.with_name(destino.stem + "-antes-restaurar.db")
        with closing(sqlite3.connect(str(destino))) as src, closing(sqlite3.connect(str(seguro))) as dst:
            src.backup(dst)

    with closing(sqlite3.connect(str(origen))) as src, closing(sqlite3.connect(str(destino))) as dst:
        src.backup(dst)
    return destino


if __name__ == "__main__":
    sys.exit(main())
