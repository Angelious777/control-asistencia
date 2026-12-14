"""Excepciones propias del sistema."""


class ErrorValidacion(Exception):
    """Los datos recibidos no son válidos (campo vacío, fecha mala, duplicado...)."""


class ErrorNoEncontrado(Exception):
    """El estudiante (u otro dato) buscado no existe."""
