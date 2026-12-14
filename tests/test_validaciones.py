"""Pruebas de validaciones de entrada y usabilidad (REQ-NF03, REQ-USAB01)."""
import os
import sqlite3
import tempfile
import unittest
from datetime import date

from asistencia import db, estudiantes, historial, registro_asistencia, validaciones
from asistencia.errores import ErrorValidacion
from asistencia.web import create_app

HOY = date(2026, 12, 11)  # viernes


def alta(conn, codigo="E001", **cambios):
    datos = dict(codigo=codigo, nombres="Ana", apellidos="Mamani", ci="1234567",
                 fecha_nacimiento="2004-05-17", correo="", telefono="", hoy=HOY)
    datos.update(cambios)
    return estudiantes.registrar_estudiante(conn, **datos)


class TestEstudianteValidaciones(unittest.TestCase):
    def setUp(self):
        self.conn = db.conectar(":memory:")
        db.inicializar(self.conn)
        self.addCleanup(self.conn.close)

    def assertRechaza(self, **cambios):
        with self.assertRaises(ErrorValidacion, msg=str(cambios)):
            alta(self.conn, **cambios)

    def test_nombres_apellidos(self):
        for malo in ("Ana2", "123", "Ana!", "A", "", "   ", "x" * 51, "Ana_Maria", None, 123):
            self.assertRechaza(nombres=malo)
        self.assertRechaza(apellidos="Mamani3")
        for bueno, codigo in (("María José", "E010"), ("O'Brien", "E011"),
                              ("De la Cruz", "E012"), ("Ana-Luz", "E013")):
            alta(self.conn, codigo=codigo, nombres=bueno, ci=f"10000{codigo[-2:]}")

    def test_codigo(self):
        for malo in ("", "E 1", "E_1", "AB", "A" * 16, "E@1", None):
            self.assertRechaza(codigo=malo)

    def test_ci(self):
        for malo in ("", "123", "1234567890", "ABC1234", "1234567-1A", "1234567-", "12.34567"):
            self.assertRechaza(ci=malo)
        alta(self.conn, codigo="E020", ci="1234568")
        self.assertEqual(estudiantes.obtener_por_codigo(self.conn, "E020")["ci"], "1234568")

    def test_complemento_opcional_y_separado(self):
        for malo in ("ABC", "1-A", "1A2", "!", "-1A"):
            self.assertRechaza(complemento=malo)
        alta(self.conn, codigo="E021", ci="1234569", complemento="1a")
        fila = estudiantes.obtener_por_codigo(self.conn, "E021")
        self.assertEqual((fila["ci"], fila["complemento"]), ("1234569", "1A"))
        self.assertEqual(estudiantes.ci_completo(fila), "1234569-1A")
        sin = alta(self.conn, codigo="E022", ci="1234570")
        self.assertEqual(sin["complemento"], "")
        self.assertEqual(estudiantes.ci_completo(estudiantes.obtener_por_codigo(self.conn, "E022")), "1234570")

    def test_mismo_ci_con_distinto_complemento(self):
        alta(self.conn, codigo="E023", ci="5555555", complemento="1A")
        alta(self.conn, codigo="E024", ci="5555555", complemento="1B")      # permitido
        self.assertRechaza(codigo="E025", ci="5555555", complemento="1a")   # mismo CI + complemento

    def test_fecha_nacimiento(self):
        for mala in ("", "17/05/2004", "2004-5-17", "2004-02-30", "2026-12-12",  # futura
                     "2020-01-01",   # menor de 14
                     "1900-01-01",   # mayor de 100
                     "abcd-ef-gh", "20040517", None):
            self.assertRechaza(fecha_nacimiento=mala)

    def test_limites_inclusivos_de_edad(self):
        alta(self.conn, codigo="E040", ci="3333333", fecha_nacimiento="2012-12-11")
        alta(self.conn, codigo="E041", ci="3333334", fecha_nacimiento="1926-12-11")
        for codigo, ci, nacimiento in (
            ("E042", "3333335", "2012-12-12"),  # todavía no cumple 14
            ("E043", "3333336", "1925-12-11"),  # ya cumplió 101
        ):
            self.assertRechaza(codigo=codigo, ci=ci, fecha_nacimiento=nacimiento)

    def test_correo_y_telefono_opcionales(self):
        for malo in ("ana@", "ana.correo.com", "@correo.com", "ana@correo"):
            self.assertRechaza(correo=malo)
        for malo in ("123", "abcdefgh", "123456789", "7123-4567x"):
            self.assertRechaza(telefono=malo)
        alta(self.conn, codigo="E030", ci="2222222", correo="ANA@Correo.com", telefono="71234567")
        fila = estudiantes.obtener_por_codigo(self.conn, "E030")
        self.assertEqual((fila["correo"], fila["telefono"]), ("ana@correo.com", "71234567"))

    def test_ci_y_codigo_unicos(self):
        alta(self.conn)
        self.assertRechaza(codigo="E002")           # mismo CI (sin complemento)
        self.assertRechaza(ci="7654321")            # mismo código

    def test_actualizar(self):
        alta(self.conn)
        alta(self.conn, codigo="E002", ci="7654321")
        estudiantes.actualizar_estudiante(self.conn, "E001", "Ana María", "Mamani", "1234567",
                                          "2004-05-17", "", "", hoy=HOY)
        self.assertEqual(estudiantes.obtener_por_codigo(self.conn, "E001")["nombres"], "Ana María")
        with self.assertRaises(ErrorValidacion):    # CI de otro estudiante
            estudiantes.actualizar_estudiante(self.conn, "E001", "Ana", "Mamani", "7654321",
                                              "2004-05-17", hoy=HOY)
        with self.assertRaises(ErrorValidacion):    # dato inválido
            estudiantes.actualizar_estudiante(self.conn, "E001", "Ana9", "Mamani", "1234567",
                                              "2004-05-17", hoy=HOY)


class TestAsistenciaYRangos(unittest.TestCase):
    def setUp(self):
        self.conn = db.conectar(":memory:")
        db.inicializar(self.conn)
        self.addCleanup(self.conn.close)
        alta(self.conn)

    def marcar(self, fecha, estado="PRESENTE", obs=""):
        return registro_asistencia.registrar_asistencia(
            self.conn, "E001", fecha, estado, obs, hoy=HOY)

    def test_fechas_de_asistencia_incorrectas(self):
        for mala in ("", None, "2026-02-30", "11-12-2026", "2026-12-12",  # futura
                     "1999-12-31",                                          # demasiado antigua
                     "2026-12-06"):                                         # domingo
            with self.assertRaises(ErrorValidacion, msg=str(mala)):
                self.marcar(mala)

    def test_fecha_anterior_al_nacimiento(self):
        with self.assertRaises(ErrorValidacion):
            self.marcar("2004-05-14")  # lunes anterior al nacimiento (2004-05-17)

    def test_observacion(self):
        with self.assertRaises(ErrorValidacion):
            self.marcar("2026-12-10", obs="x" * 201)
        with self.assertRaises(ErrorValidacion):
            self.marcar("2026-12-10", obs="hola\x00mundo")
        self.assertEqual(self.marcar("2026-12-10", obs="  llegó   tarde ")["accion"], "creada")

    def test_codigo_con_formato_invalido_no_llega_a_la_bd(self):
        with self.assertRaises(ErrorValidacion):
            registro_asistencia.registrar_asistencia(
                self.conn, "E 1; DROP TABLE", "2026-12-10", "PRESENTE", hoy=HOY)

    def test_rango_del_historial(self):
        casos = [("2026-12-10", "2026-12-01"),   # desde > hasta
                 ("2026-12-12", None),            # desde futura
                 (None, "2027-01-01"),            # hasta futura
                 ("2026-13-01", None),            # mes irreal
                 ("hola", None),
                 ("1999-01-01", None)]            # anterior al mínimo
        for desde, hasta in casos:
            with self.assertRaises(ErrorValidacion, msg=f"{desde} {hasta}"):
                historial.consultar_historial(self.conn, "E001", desde, hasta, hoy=HOY)
        # rango válido (vacío) no falla
        self.assertEqual(historial.consultar_historial(self.conn, "E001", "", "", hoy=HOY), [])

    def test_calcular_edad(self):
        self.assertEqual(validaciones.calcular_edad(date(2004, 12, 11), HOY), 22)
        self.assertEqual(validaciones.calcular_edad(date(2004, 12, 12), HOY), 21)


class TestWebValidaciones(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cli = create_app(os.path.join(self.tmp.name, "t.db")).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def datos(self, **cambios):
        d = {"codigo": "E1X", "nombres": "Ana", "apellidos": "Paz", "ci": "1234567",
             "fecha_nacimiento": "2004-05-17", "correo": "", "telefono": ""}
        d.update(cambios)
        return d

    def test_rechaza_y_conserva_lo_escrito(self):
        r = self.cli.post("/estudiantes/nuevo", data=self.datos(nombres="Ana123"))
        self.assertEqual(r.status_code, 400)
        html = r.get_data(as_text=True)
        self.assertIn("Nombres: solo puede tener letras", html)
        self.assertIn('value="Paz"', html)            # no pierde lo que escribió

    def test_ejemplos_de_formato_en_formularios(self):
        html = self.cli.get("/estudiantes/nuevo").get_data(as_text=True)
        for ejemplo in ("Ej: E001", "Ej: María José", "Ej: 1234567", "Ej: 1A",
                        "Ej: 71234567", "Ej: ana@correo.com"):
            self.assertIn(ejemplo, html)
        self.assertIn("Ej: 2004-05-17", html)

    def test_alta_edicion_y_filtro_invalido(self):
        self.assertEqual(self.cli.post("/estudiantes/nuevo", data=self.datos()).status_code, 302)
        self.assertEqual(self.cli.get("/estudiantes/E1X/editar").status_code, 200)
        r = self.cli.post("/estudiantes/E1X/editar", data=self.datos(nombres="Ana María"))
        self.assertEqual(r.status_code, 302)
        r = self.cli.post("/estudiantes/E1X/editar", data=self.datos(ci="abc"))
        self.assertEqual(r.status_code, 400)
        r = self.cli.get("/historial/E1X?desde=2026-03-10&hasta=2026-03-01")
        self.assertEqual(r.status_code, 200)
        self.assertIn("&#39;Desde&#39; no puede ser posterior a &#39;Hasta&#39;", r.get_data(as_text=True))

    def test_asistencia_domingo_rechazada(self):
        self.cli.post("/estudiantes/nuevo", data=self.datos())
        r = self.cli.post("/asistencia", data={"codigo": "E1X", "fecha": "2026-12-06",
                                                "estado": "PRESENTE"})
        self.assertEqual(r.status_code, 400)

    def test_rutas_inexistentes_y_estudiante_inexistente(self):
        self.assertEqual(self.cli.get("/no-existe").status_code, 404)
        self.assertEqual(self.cli.get("/estudiantes/NOPE/editar").status_code, 302)
        self.assertEqual(self.cli.get("/historial/NOPE").status_code, 302)


class TestPaginasSeparadas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.cli = create_app(os.path.join(self.tmp.name, "t.db")).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_lista_tiene_boton_y_no_formulario(self):
        html = self.cli.get("/estudiantes").get_data(as_text=True)
        self.assertIn('href="/estudiantes/nuevo"', html)
        self.assertNotIn("<form", html)

    def test_navegacion_en_todas_las_paginas(self):
        for ruta in ("/", "/estudiantes", "/estudiantes/nuevo", "/asistencia", "/porcentajes", "/requisitos"):
            html = self.cli.get(ruta).get_data(as_text=True)
            for enlace in ("/estudiantes/nuevo", "/asistencia", "/requisitos"):
                self.assertIn(f'href="{enlace}"', html, msg=ruta)

    def test_ci_y_complemento_se_ven_juntos(self):
        datos = {"codigo": "E1X", "nombres": "Ana", "apellidos": "Paz", "ci": "1234567",
                 "complemento": "1a", "fecha_nacimiento": "2004-05-17"}
        self.assertEqual(self.cli.post("/estudiantes/nuevo", data=datos).status_code, 302)
        self.assertIn("1234567-1A", self.cli.get("/estudiantes").get_data(as_text=True))
        self.assertIn("1234567-1A", self.cli.get("/historial/E1X").get_data(as_text=True))
        # en el formulario de edición siguen en campos separados
        editar = self.cli.get("/estudiantes/E1X/editar").get_data(as_text=True)
        self.assertIn('name="complemento" type="text" value="1A"', editar)

    def test_pagina_requisitos(self):
        html = self.cli.get("/requisitos").get_data(as_text=True)
        for id_ in ("REQ-F01", "REQ-F05", "REQ-NF01", "REQ-NF03", "REQ-USAB01",
                    "REQ-DOM01", "REQ-DOM02", "REQ-DOM03", "REQ-DOM04",
                    "REQ-DOM05", "REQ-DOM06"):
            self.assertIn(id_, html)


class TestMigracion(unittest.TestCase):
    def test_ci_con_guion_de_la_version_1_1_se_separa(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE estudiantes (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT NOT NULL UNIQUE,"
                     " nombres TEXT NOT NULL, apellidos TEXT NOT NULL, ci TEXT UNIQUE, fecha_nacimiento TEXT,"
                     " correo TEXT, telefono TEXT, creado_en TEXT DEFAULT '')")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos, ci) VALUES ('E001', 'Ana', 'Paz', '1234567-1A')")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos, ci) VALUES ('E002', 'Luis', 'Paz', '7654321')")
        db.inicializar(conn)
        db.inicializar(conn)  # repetir no debe romper nada
        a = estudiantes.obtener_por_codigo(conn, "E001")
        b = estudiantes.obtener_por_codigo(conn, "E002")
        self.assertEqual((a["ci"], a["complemento"]), ("1234567", "1A"))
        self.assertEqual((b["ci"], b["complemento"]), ("7654321", ""))

    def test_base_antigua_recibe_columnas_nuevas(self):
        import sqlite3
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE estudiantes (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT NOT NULL UNIQUE,"
                     " nombres TEXT NOT NULL, apellidos TEXT NOT NULL, creado_en TEXT DEFAULT '')")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos) VALUES ('E001', 'Ana', 'Paz')")
        db.inicializar(conn)
        fila = estudiantes.obtener_por_codigo(conn, "E001")
        self.assertIsNone(fila["ci"])
        estudiantes.actualizar_estudiante(conn, "E001", "Ana", "Paz", "1234567", "2004-05-17", hoy=HOY)
        self.assertEqual(estudiantes.obtener_por_codigo(conn, "E001")["ci"], "1234567")

    def test_migracion_rechaza_combinacion_duplicada_e_informa(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("CREATE TABLE estudiantes (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT NOT NULL UNIQUE,"
                     " nombres TEXT NOT NULL, apellidos TEXT NOT NULL, ci TEXT,"
                     " fecha_nacimiento TEXT, correo TEXT, telefono TEXT)")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos, ci) "
                     "VALUES ('E001', 'Ana', 'Paz', '1234567-1A')")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos, ci) "
                     "VALUES ('E002', 'Luis', 'Paz', '1234567-1A')")
        with self.assertRaisesRegex(sqlite3.IntegrityError,
                                    "CI/complemento duplicado"):
            db.inicializar(conn)

    def test_migracion_preserva_asistencias(self):
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("CREATE TABLE estudiantes (id INTEGER PRIMARY KEY AUTOINCREMENT, codigo TEXT NOT NULL UNIQUE,"
                     " nombres TEXT NOT NULL, apellidos TEXT NOT NULL, ci TEXT UNIQUE)")
        conn.execute("INSERT INTO estudiantes (codigo, nombres, apellidos, ci) "
                     "VALUES ('E001', 'Ana', 'Paz', '1234567-1A')")
        conn.execute("CREATE TABLE asistencias (id INTEGER PRIMARY KEY AUTOINCREMENT,"
                     " estudiante_id INTEGER NOT NULL REFERENCES estudiantes(id),"
                     " fecha TEXT NOT NULL, estado TEXT NOT NULL)")
        conn.execute("INSERT INTO asistencias (estudiante_id, fecha, estado) "
                     "VALUES (1, '2026-12-10', 'PRESENTE')")
        db.inicializar(conn)
        db.inicializar(conn)
        fila = conn.execute("SELECT estudiante_id, fecha, estado FROM asistencias").fetchone()
        self.assertEqual((fila["estudiante_id"], fila["fecha"], fila["estado"]),
                         (1, "2026-12-10", "PRESENTE"))

    def test_respaldo_y_restauracion(self):
        from scripts.respaldo import restaurar

        with tempfile.TemporaryDirectory() as tmp:
            origen = os.path.join(tmp, "origen.db")
            destino = os.path.join(tmp, "destino.db")
            conn = db.conectar(origen)
            db.inicializar(conn)
            conn.execute("INSERT INTO estudiantes "
                         "(codigo, nombres, apellidos, ci, complemento, fecha_nacimiento) "
                         "VALUES ('E001', 'Ana', 'Paz', '1234567', '', '2004-05-17')")
            conn.commit()
            conn.close()

            restaurado = restaurar(origen, destino)
            copia = db.conectar(restaurado)
            try:
                fila = copia.execute(
                    "SELECT codigo FROM estudiantes WHERE codigo='E001'"
                ).fetchone()
            finally:
                copia.close()
            self.assertEqual(fila["codigo"], "E001")


if __name__ == "__main__":
    unittest.main()
