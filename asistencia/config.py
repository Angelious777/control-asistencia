"""Configuración central del sistema. Cambiar valores aquí, no en el código."""
import os
from datetime import date, time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Base de datos (SQLite). Se puede cambiar con la variable de entorno ASISTENCIA_DB.
DB_PATH = os.environ.get("ASISTENCIA_DB", str(BASE_DIR / "datos" / "asistencia.db"))

# --- Reglas de negocio de la asistencia (REQ-F02, REQ-F04) ---
ESTADOS_VALIDOS = ("PRESENTE", "TARDANZA", "AUSENTE", "JUSTIFICADO")

# Cuánto cuenta una tardanza para el porcentaje (1.0 = como presente, 0 = como ausente).
PESO_TARDANZA = 0.5

# Porcentaje mínimo de asistencia exigido.
UMBRAL_ASISTENCIA = 80.0

# --- Límites de validación de datos (REQ-NF03) ---
LARGO_NOMBRE = (2, 50)            # nombres y apellidos
LARGO_CODIGO = (3, 15)
MAX_CORREO = 100
MAX_OBSERVACION = 200
EDAD_MINIMA = 14                  # años cumplidos para ser estudiante
EDAD_MAXIMA = 100
FECHA_MINIMA_ASISTENCIA = date(2000, 1, 1)   # no se aceptan fechas anteriores

# --- Disponibilidad (REQ-NF02) ---
# Horas académicas en las que el sistema debe estar disponible.
# dias: 0 = lunes ... 6 = domingo. La hora es la del servidor (America/La_Paz).
# Estos días también son los únicos en los que se acepta registrar asistencia.
HORARIO_ACADEMICO = {
    "dias": (0, 1, 2, 3, 4, 5),
    "inicio": time(7, 0),
    "fin": time(22, 0),
}
