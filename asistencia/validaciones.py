"""Validaciones reutilizables de datos de entrada (REQ-NF03).

Todas las funciones:
  - aceptan cualquier valor (incluso None o números) sin romperse,
  - devuelven el dato limpio y normalizado,
  - lanzan ErrorValidacion con un mensaje claro si el dato es incorrecto.

Los campos opcionales devuelven "" cuando vienen vacíos.
Las mismas reglas se repiten en el HTML (atributos pattern, min, max...) solo como
ayuda al usuario; la validación que cuenta es la de este archivo.
"""
import re
from datetime import date

from . import config
from .errores import ErrorValidacion

# Letras latinas (con tildes, ñ, ü); sin números ni símbolos.
_LETRAS = "A-Za-zÀ-ÖØ-öø-ÿ"
RE_NOMBRE = re.compile(rf"^[{_LETRAS}]+(?:[ '\-][{_LETRAS}]+)*$")
RE_CODIGO = re.compile(r"^[A-Z0-9][A-Z0-9\-]*$")
RE_CI = re.compile(r"^\d{6,9}$")
RE_COMPLEMENTO = re.compile(r"^[0-9A-Z]{1,2}$")
RE_FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_CORREO = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$")
RE_TELEFONO = re.compile(r"^\d{7,8}$")

# Mismos formatos para el atributo `pattern` de los formularios HTML.
PATRONES_HTML = {
    "nombre": rf"[{_LETRAS}]+([ '\-][{_LETRAS}]+)*",
    "codigo": r"[A-Za-z0-9][A-Za-z0-9\-]*",
    "ci": r"[0-9]{6,9}",
    "complemento": r"[0-9A-Za-z]{1,2}",
    "telefono": r"[0-9]{7,8}",
}


# ---------------------------------------------------------------- utilidades
def _como_texto(valor, campo):
    """Convierte a texto limpio (sin espacios repetidos). None -> ''."""
    if valor is None:
        return ""
    if not isinstance(valor, str):
        raise ErrorValidacion(f"{campo}: el valor debe ser texto.")
    texto = " ".join(valor.split())
    if any(ord(c) < 32 or ord(c) == 127 for c in texto):
        raise ErrorValidacion(f"{campo}: contiene caracteres no permitidos.")
    return texto


def _vacio(valor):
    return valor is None or (isinstance(valor, str) and valor.strip() == "")


def _restar_anios(fecha, anios):
    try:
        return fecha.replace(year=fecha.year - anios)
    except ValueError:  # 29 de febrero
        return fecha.replace(year=fecha.year - anios, day=28)


def calcular_edad(nacimiento, hoy):
    cumplio = (hoy.month, hoy.day) >= (nacimiento.month, nacimiento.day)
    return hoy.year - nacimiento.year - (0 if cumplio else 1)


def rango_fecha_nacimiento(hoy):
    """(fecha más antigua, fecha más reciente) aceptadas para nacimiento."""
    return _restar_anios(hoy, config.EDAD_MAXIMA), _restar_anios(hoy, config.EDAD_MINIMA)


# ------------------------------------------------------------ campos de texto
def validar_nombre(valor, campo):
    texto = _como_texto(valor, campo)
    minimo, maximo = config.LARGO_NOMBRE
    if not texto:
        raise ErrorValidacion(f"{campo}: es obligatorio.")
    if not minimo <= len(texto) <= maximo:
        raise ErrorValidacion(f"{campo}: debe tener entre {minimo} y {maximo} caracteres.")
    if not RE_NOMBRE.match(texto):
        raise ErrorValidacion(
            f"{campo}: solo puede tener letras, espacios, guion o apóstrofe (sin números ni símbolos)."
        )
    return texto


def validar_codigo(valor):
    texto = _como_texto(valor, "Código").upper()
    minimo, maximo = config.LARGO_CODIGO
    if not texto:
        raise ErrorValidacion("Código: es obligatorio.")
    if not minimo <= len(texto) <= maximo:
        raise ErrorValidacion(f"Código: debe tener entre {minimo} y {maximo} caracteres.")
    if not RE_CODIGO.match(texto):
        raise ErrorValidacion("Código: solo letras, números y guion, sin espacios (ej: E001).")
    return texto


def validar_ci(valor):
    texto = _como_texto(valor, "CI").replace(" ", "")
    if not texto:
        raise ErrorValidacion("CI: es obligatorio.")
    if not RE_CI.match(texto):
        raise ErrorValidacion("CI: debe tener de 6 a 9 dígitos, solo números (el complemento va en su propio campo).")
    return texto


def validar_complemento(valor):
    """Opcional. Complemento del CI (ej: 1A), sin guion."""
    texto = _como_texto(valor, "Complemento").upper().replace(" ", "")
    if not texto:
        return ""
    if not RE_COMPLEMENTO.match(texto):
        raise ErrorValidacion("Complemento: 1 o 2 letras o números, sin guion (ej: 1A).")
    return texto


def validar_correo(valor):
    """Opcional."""
    texto = _como_texto(valor, "Correo").lower().replace(" ", "")
    if not texto:
        return ""
    if len(texto) > config.MAX_CORREO or not RE_CORREO.match(texto):
        raise ErrorValidacion("Correo: formato inválido (ej: ana@correo.com).")
    return texto


def validar_telefono(valor):
    """Opcional."""
    texto = _como_texto(valor, "Teléfono").replace(" ", "")
    if not texto:
        return ""
    if not RE_TELEFONO.match(texto):
        raise ErrorValidacion("Teléfono: debe tener 7 u 8 dígitos, solo números (ej: 71234567).")
    return texto


def validar_observacion(valor):
    """Opcional."""
    texto = _como_texto(valor, "Observación")
    if len(texto) > config.MAX_OBSERVACION:
        raise ErrorValidacion(f"Observación: máximo {config.MAX_OBSERVACION} caracteres.")
    return texto


# -------------------------------------------------------------------- fechas
def validar_fecha(valor, campo, hoy, minima=None):
    """Fecha obligatoria 'AAAA-MM-DD': real, no futura y no anterior a `minima`."""
    texto = _como_texto(valor, campo)
    if not texto:
        raise ErrorValidacion(f"{campo}: es obligatoria.")
    if not RE_FECHA.match(texto):
        raise ErrorValidacion(f"{campo}: debe tener formato AAAA-MM-DD (ej: 2026-03-15).")
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        raise ErrorValidacion(f"{campo}: no es una fecha real (revise día y mes).")
    if fecha > hoy:
        raise ErrorValidacion(f"{campo}: no puede ser una fecha futura.")
    if minima is not None and fecha < minima:
        raise ErrorValidacion(f"{campo}: no puede ser anterior al {minima.isoformat()}.")
    return fecha


def validar_fecha_nacimiento(valor, hoy):
    minima, _ = rango_fecha_nacimiento(hoy)
    nacimiento = validar_fecha(valor, "Fecha de nacimiento", hoy, minima)
    if calcular_edad(nacimiento, hoy) < config.EDAD_MINIMA:
        raise ErrorValidacion(
            f"Fecha de nacimiento: el estudiante debe tener al menos {config.EDAD_MINIMA} años."
        )
    return nacimiento


def validar_rango_fechas(desde, hasta, hoy):
    """Rango opcional para consultas. Devuelve (desde, hasta) como date o None."""
    desde_obj = None
    hasta_obj = None
    if not _vacio(desde):
        desde_obj = validar_fecha(desde, "Desde", hoy, config.FECHA_MINIMA_ASISTENCIA)
    if not _vacio(hasta):
        hasta_obj = validar_fecha(hasta, "Hasta", hoy, config.FECHA_MINIMA_ASISTENCIA)
    if desde_obj is not None and hasta_obj is not None and desde_obj > hasta_obj:
        raise ErrorValidacion("Rango inválido: 'Desde' no puede ser posterior a 'Hasta'.")
    return desde_obj, hasta_obj
