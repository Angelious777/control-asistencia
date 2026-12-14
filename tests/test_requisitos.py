"""Comprueba que la página /requisitos y docs/REQUISITOS.md hablan de los mismos requisitos."""
import unittest
from pathlib import Path

from asistencia import requisitos

DOC = Path(__file__).resolve().parent.parent / "docs" / "REQUISITOS.md"


class TestRequisitosSincronizados(unittest.TestCase):
    def test_todos_los_ids_estan_en_el_documento(self):
        texto = DOC.read_text(encoding="utf-8")
        for req in requisitos.FUNCIONALES + requisitos.NO_FUNCIONALES:
            self.assertIn(f"| {req['id']} ", texto, msg=f"{req['id']} falta en docs/REQUISITOS.md")

    def test_ids_sin_repetir_y_con_datos(self):
        todos = requisitos.FUNCIONALES + requisitos.NO_FUNCIONALES
        ids = [r["id"] for r in todos]
        self.assertEqual(len(ids), len(set(ids)))
        for r in todos:
            self.assertTrue(r["nombre"] and r["descripcion"])


if __name__ == "__main__":
    unittest.main()
