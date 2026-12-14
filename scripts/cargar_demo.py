"""Carga datos de ejemplo para probar rápido.  Uso: python scripts/cargar_demo.py"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asistencia import db, estudiantes, registro_asistencia  # noqa: E402
from asistencia.errores import ErrorValidacion  # noqa: E402

ESTUDIANTES = [
    ("E001", "Ana", "Mamani Quispe"),
    ("E002", "Luis", "Rojas Flores"),
    ("E003", "María", "Condori Vargas"),
]
PATRON = ["PRESENTE", "PRESENTE", "TARDANZA", "AUSENTE", "PRESENTE", "JUSTIFICADO", "PRESENTE"]


def main():
    conn = db.conectar()
    db.inicializar(conn)
    for codigo, nombres, apellidos in ESTUDIANTES:
        try:
            estudiantes.registrar_estudiante(conn, codigo, nombres, apellidos)
        except ErrorValidacion:
            pass  # ya existía
    hoy = date.today()
    for i, (codigo, _, _) in enumerate(ESTUDIANTES):
        for dia in range(7):
            fecha = (hoy - timedelta(days=dia + 1)).isoformat()
            estado = PATRON[(dia + i * 2) % len(PATRON)]
            registro_asistencia.registrar_asistencia(
                conn, codigo, fecha, estado, sobrescribir=True)
    conn.close()
    print("Datos de ejemplo cargados.")


if __name__ == "__main__":
    main()
