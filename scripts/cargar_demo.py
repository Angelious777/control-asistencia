"""Carga datos de ejemplo para probar rápido.  Uso: python scripts/cargar_demo.py"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asistencia import config, db, estudiantes, registro_asistencia  # noqa: E402
from asistencia.errores import ErrorValidacion  # noqa: E402

ESTUDIANTES = [
    dict(codigo="E001", nombres="Ana", apellidos="Mamani Quispe", ci="7654321",
         fecha_nacimiento="2004-05-17", correo="ana@correo.com", telefono="71234567"),
    dict(codigo="E002", nombres="Luis", apellidos="Rojas Flores", ci="8123456", complemento="1A",
         fecha_nacimiento="2003-11-02", telefono="68765432"),
    dict(codigo="E003", nombres="María José", apellidos="Condori Vargas", ci="9012345",
         fecha_nacimiento="2005-01-28"),
]
PATRON = ["PRESENTE", "PRESENTE", "TARDANZA", "AUSENTE", "PRESENTE", "JUSTIFICADO", "PRESENTE"]


def main():
    conn = db.conectar()
    db.inicializar(conn)
    for datos in ESTUDIANTES:
        try:
            estudiantes.registrar_estudiante(conn, **datos)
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
                conn, datos["codigo"], fecha.isoformat(), PATRON[(n + i * 2) % len(PATRON)],
                sobrescribir=True)
            n += 1
    conn.close()
    print("Datos de ejemplo cargados.")


if __name__ == "__main__":
    main()
