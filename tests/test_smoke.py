"""Pruebas de humo: comprueban que cada requisito funciona en su camino básico.

NO son la evaluación de caja blanca (McCabe); esa se agregará aparte.
"""
import os
import sqlite3
import tempfile
import unittest
from datetime import date, datetime

from asistencia import (calculo_porcentaje, db, disponibilidad, estudiantes,
                        historial, registro_asistencia)
from asistencia.errores import ErrorNoEncontrado, ErrorValidacion
from asistencia.web import create_app

HOY = date(2026, 12, 11)


class BaseConBD(unittest.TestCase):
    def setUp(self):
        self.conn = db.conectar(":memory:")
        db.inicializar(self.conn)
        estudiantes.registrar_estudiante(
            self.conn, "e001", "Ana", "Mamani", "1234567", "2004-05-17", hoy=HOY)

    def tearDown(self):
        self.conn.close()

    def marcar(self, fecha, estado, **kw):
        return registro_asistencia.registrar_asistencia(
            self.conn, "E001", fecha, estado, hoy=HOY, **kw)


class TestREQF01(BaseConBD):
    def test_registra_y_normaliza_codigo(self):
        self.assertEqual(estudiantes.obtener_por_codigo(self.conn, " e001 ")["nombres"], "Ana")

    def test_rechaza_duplicado_y_vacios(self):
        with self.assertRaises(ErrorValidacion):
            estudiantes.registrar_estudiante(
                self.conn, "E001", "Otro", "Otro", "7654321", "2004-05-17", hoy=HOY)
        with self.assertRaises(ErrorValidacion):
            estudiantes.registrar_estudiante(
                self.conn, "E002", "", "Perez", "7654321", "2004-05-17", hoy=HOY)


class TestREQF02(BaseConBD):
    def test_registro_basico(self):
        r = self.marcar("2026-12-10", "presente")
        self.assertEqual((r["accion"], r["estado"]), ("creada", "PRESENTE"))

    def test_errores(self):
        with self.assertRaises(ErrorValidacion):
            self.marcar("2026-12-10", "XXX")
        with self.assertRaises(ErrorValidacion):
            self.marcar("10/12/2026", "PRESENTE")
        with self.assertRaises(ErrorValidacion):
            self.marcar("2026-12-12", "PRESENTE")  # futura
        with self.assertRaises(ErrorNoEncontrado):
            registro_asistencia.registrar_asistencia(
                self.conn, "NOEXISTE", "2026-12-10", "PRESENTE", hoy=HOY)

    def test_duplicado_y_sobrescribir(self):
        self.marcar("2026-12-10", "PRESENTE")
        with self.assertRaises(ErrorValidacion):
            self.marcar("2026-12-10", "AUSENTE")
        r = self.marcar("2026-12-10", "AUSENTE", sobrescribir=True)
        self.assertEqual(r["accion"], "actualizada")
        total = self.conn.execute(
            "SELECT count(*) FROM asistencias WHERE estudiante_id = 1 AND fecha = '2026-12-10'"
        ).fetchone()[0]
        self.assertEqual(total, 1)

    def test_base_rechaza_asistencia_duplicada(self):
        self.marcar("2026-12-10", "PRESENTE")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO asistencias (estudiante_id, fecha, estado) "
                "VALUES (1, '2026-12-10', 'AUSENTE')"
            )


class TestREQF03(BaseConBD):
    def test_orden_y_filtro(self):
        for f in ("2026-12-01", "2026-12-02", "2026-12-03"):
            self.marcar(f, "PRESENTE")
        todo = historial.consultar_historial(self.conn, "E001")
        self.assertEqual([r["fecha"] for r in todo], ["2026-12-03", "2026-12-02", "2026-12-01"])
        rango = historial.consultar_historial(self.conn, "E001", "2026-12-02", "2026-12-02")
        self.assertEqual(len(rango), 1)

    def test_estudiante_inexistente_y_rango_invalido(self):
        with self.assertRaises(ErrorNoEncontrado):
            historial.consultar_historial(self.conn, "NOPE")
        with self.assertRaises(ErrorValidacion):
            historial.consultar_historial(self.conn, "E001", "2026-12-05", "2026-12-01")


class TestREQF04(BaseConBD):
    def test_calculo_mixto(self):
        # PRESENTE(1) + TARDANZA(0.5) + AUSENTE(0) = 1.5 de 3 clases; JUSTIFICADO no cuenta
        r = calculo_porcentaje.calcular_porcentaje_desde_estados(
            ["PRESENTE", "TARDANZA", "AUSENTE", "JUSTIFICADO"])
        self.assertEqual(r["porcentaje"], 50.0)
        self.assertEqual(r["total_clases"], 3)
        self.assertEqual(r["justificadas"], 1)
        self.assertFalse(r["cumple_minimo"])

    def test_sin_clases(self):
        r = calculo_porcentaje.calcular_porcentaje_desde_estados(["JUSTIFICADO"])
        self.assertIsNone(r["porcentaje"])

    def test_umbral_del_80_por_ciento_inclusive(self):
        cumple = calculo_porcentaje.calcular_porcentaje_desde_estados(
            ["PRESENTE", "PRESENTE", "PRESENTE", "PRESENTE", "AUSENTE"])
        no_cumple = calculo_porcentaje.calcular_porcentaje_desde_estados(
            ["PRESENTE", "PRESENTE", "PRESENTE", "AUSENTE", "AUSENTE"])
        self.assertEqual(cumple["porcentaje"], 80.0)
        self.assertTrue(cumple["cumple_minimo"])
        self.assertFalse(no_cumple["cumple_minimo"])

    def test_desde_base_de_datos(self):
        self.marcar("2026-12-01", "PRESENTE")
        self.marcar("2026-12-02", "PRESENTE")
        r = calculo_porcentaje.calcular_porcentaje(self.conn, "E001")
        self.assertEqual(r["porcentaje"], 100.0)
        self.assertTrue(r["cumple_minimo"])


class TestREQNF01(BaseConBD):
    def test_la_bd_rechaza_estado_invalido_aunque_se_salte_python(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO asistencias (estudiante_id, fecha, estado) VALUES (1, '2026-12-01', 'XXX')")

    def test_la_bd_rechaza_estudiante_inexistente(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(
                "INSERT INTO asistencias (estudiante_id, fecha, estado) VALUES (999, '2026-12-01', 'PRESENTE')")


class TestREQNF02(unittest.TestCase):
    def test_horario_academico(self):
        self.assertTrue(disponibilidad.en_horario_academico(datetime(2026, 12, 10, 9, 0)))   # jueves
        self.assertFalse(disponibilidad.en_horario_academico(datetime(2026, 12, 10, 23, 0)))  # muy tarde
        self.assertFalse(disponibilidad.en_horario_academico(datetime(2026, 12, 13, 9, 0)))   # domingo

    def test_ruta_salud(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(os.path.join(tmp, "t.db"))
            resp = app.test_client().get("/salud")
            self.assertEqual(resp.status_code, 200)
            info = resp.get_json()
            self.assertEqual(info["estado"], "ok")
            self.assertTrue(info["aplicacion"])
            self.assertTrue(info["base_datos"])
            self.assertIn("tiempo_respuesta_ms", info)
            self.assertIn("hora_servidor", info)


class TestWebFlujo(unittest.TestCase):
    def test_flujo_completo(self):
        with tempfile.TemporaryDirectory() as tmp:
            cli = create_app(os.path.join(tmp, "t.db")).test_client()
            cli.post("/estudiantes/nuevo", data={"codigo": "E01", "nombres": "Ana", "apellidos": "Paz",
                                           "ci": "1234567", "fecha_nacimiento": "2004-05-17"})
            cli.post("/asistencia", data={"codigo": "E01", "fecha": "2026-01-05", "estado": "PRESENTE"})
            self.assertEqual(cli.get("/historial/E01").status_code, 200)
            self.assertIn(b"100.0%", cli.get("/historial/E01").data)
            self.assertEqual(cli.get("/porcentajes").status_code, 200)


if __name__ == "__main__":
    unittest.main()
