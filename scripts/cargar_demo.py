"""Carga datos de ejemplo para probar rápido.  Uso: python scripts/cargar_demo.py"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asistencia import config, db, estudiantes, registro_asistencia  # noqa: E402
from asistencia.errores import ErrorValidacion  # noqa: E402

# (codigo, nombres, apellidos, ci, fecha_nacimiento, correo, telefono)
ESTUDIANTES = [
    ("E001", "Ana", "Mamani Quispe", "7654321", "2004-05-17", "ana@correo.com", "71234567"),
    ("E002", "Luis", "Rojas Flores", "8123456-1A", "2003-11-02", "", "68765432"),
    ("E003", "María José", "Condori Vargas", "9012345", "2005-01-28", "", ""),
]
PATRON = ["PRESENTE", "PRESENTE", "TARDANZA", "AUSENTE", "PRESENTE", "JUSTIFICADO", "PRESENTE"]


def main():
    conn = db.conectar()
    db.inicializar(conn)
    for datos in ESTUDIANTES:
        try:
            estudiantes.registrar_estudiante(conn, *datos)
        except ErrorValidacion:
            pass  # ya existía
    hoy = date.today()
    dias_validos = config.HORARIO_ACADEMICO["dias"]
    for i, datos in enumerate(ESTUDIANTES):
        n = 0
        for atras in range(1, 15):
            fecha = hoy - timedelta(days=atras)
            if fecha.weekday() not in dias_validos:
                continue  # solo días académicos
            registro_asistencia.registrar_asistencia(
                conn, datos[0], fecha.isoformat(), PATRON[(n + i * 2) % len(PATRON)],
                sobrescribir=True)
            n += 1
    conn.close()
    print("Datos de ejemplo cargados.")


if __name__ == "__main__":
    main()
