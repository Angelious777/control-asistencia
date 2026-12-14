"""Comprueba que la página /requisitos y docs/REQUISITOS.md hablan de los mismos requisitos."""
import re
import unittest
from pathlib import Path

from asistencia import requisitos

DOC = Path(__file__).resolve().parent.parent / "docs" / "REQUISITOS.md"


class TestRequisitosSincronizados(unittest.TestCase):
    def requisitos_documentados(self):
        return (requisitos.FUNCIONALES + requisitos.NO_FUNCIONALES
                + requisitos.USABILIDAD + requisitos.DOMINIO)

    def test_todos_los_ids_estan_en_el_documento(self):
        texto = DOC.read_text(encoding="utf-8")
        for req in self.requisitos_documentados():
            self.assertIn(f"| {req['id']} ", texto, msg=f"{req['id']} falta en docs/REQUISITOS.md")

    def test_ids_sin_repetir_y_con_datos(self):
        todos = self.requisitos_documentados()
        ids = [r["id"] for r in todos]
        self.assertEqual(len(ids), len(set(ids)))
        for r in todos:
            self.assertTrue(r["nombre"] and r["descripcion"])
            self.assertIsNotNone(re.fullmatch(r"REQ-(?:F|NF|DOM|USAB)\d{2}", r["id"]))

    def test_dominios_y_usabilidad_publicados_en_la_pagina(self):
        from asistencia.web import create_app

        app = create_app(":memory:")
        html = app.test_client().get("/requisitos").get_data(as_text=True)
        for req in requisitos.USABILIDAD + requisitos.DOMINIO:
            self.assertIn(req["id"], html)


if __name__ == "__main__":
    unittest.main()
