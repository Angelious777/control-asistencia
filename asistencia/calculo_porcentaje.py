"""REQ-F04: calcular el porcentaje de asistencia.   *** MÓDULO 2 para el análisis de McCabe ***

Funciones del módulo:
  - calcular_porcentaje_desde_estados(estados)   (lógica pura, sin base de datos)
  - calcular_porcentaje(conn, codigo, desde, hasta)  (lee el historial y delega)

Reglas de cálculo:
  - PRESENTE    suma 1 asistencia y cuenta como clase.
  - TARDANZA    suma config.PESO_TARDANZA y cuenta como clase.
  - AUSENTE     suma 0 y cuenta como clase.
  - JUSTIFICADO no cuenta como clase (se excluye del total).
  - porcentaje = asistidas / clases * 100 (None si no hay clases contables).
"""
from . import config
from .errores import ErrorValidacion
from .historial import consultar_historial


def calcular_porcentaje_desde_estados(estados):
    """Calcula el porcentaje a partir de una lista de estados (texto)."""
    asistidas = 0.0
    total_clases = 0
    justificadas = 0

    for estado in estados:
        if estado == "JUSTIFICADO":
            justificadas += 1
            continue

        total_clases += 1
        if estado == "PRESENTE":
            asistidas += 1
        elif estado == "TARDANZA":
            asistidas += config.PESO_TARDANZA
        elif estado == "AUSENTE":
            asistidas += 0
        else:
            raise ErrorValidacion(f"Estado desconocido en el cálculo: {estado}")

    if total_clases == 0:
        return {
            "total_clases": 0,
            "asistidas": 0.0,
            "justificadas": justificadas,
            "porcentaje": None,
            "cumple_minimo": None,
        }

    porcentaje = round(asistidas / total_clases * 100, 2)
    return {
        "total_clases": total_clases,
        "asistidas": asistidas,
        "justificadas": justificadas,
        "porcentaje": porcentaje,
        "cumple_minimo": porcentaje >= config.UMBRAL_ASISTENCIA,
    }


def calcular_porcentaje(conn, codigo, desde=None, hasta=None, hoy=None):
    """Porcentaje de asistencia de un estudiante (opcionalmente en un rango de fechas)."""
    registros = consultar_historial(conn, codigo, desde, hasta, hoy)
    estados = [r["estado"] for r in registros]
    return calcular_porcentaje_desde_estados(estados)
