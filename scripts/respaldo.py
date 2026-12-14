"""Crea una copia de seguridad de la base de datos (apoya REQ-NF01 y REQ-NF02).

Uso:  python scripts/respaldo.py
Se puede programar (cron / Programador de tareas) fuera del horario académico.
"""
import sqlite3
import sys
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

    with sqlite3.connect(origen) as src, sqlite3.connect(destino) as dst:
        src.backup(dst)  # copia consistente aunque el sistema esté en uso
    print(f"Respaldo creado: {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
