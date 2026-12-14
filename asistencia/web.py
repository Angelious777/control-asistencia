"""Interfaz web (Flask). Solo conecta formularios con los módulos del núcleo."""
import os
import sqlite3
import logging
from contextlib import closing
from datetime import date

from flask import Flask, flash, g, jsonify, redirect, render_template, request, url_for

from . import (calculo_porcentaje, config, db, disponibilidad, estudiantes,
               historial, registro_asistencia, requisitos, validaciones)
from .errores import ErrorNoEncontrado, ErrorValidacion

CAMPOS_ESTUDIANTE = ("codigo", "nombres", "apellidos", "ci", "complemento",
                     "fecha_nacimiento", "correo", "telefono")


def _valores_formulario(campos):
    """Lee los campos del formulario como texto (vacío si no vienen)."""
    return {c: request.form.get(c, "") for c in campos}


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("ASISTENCIA_SECRET", "cambiar-en-produccion")
    app.config["DB_PATH"] = db_path or config.DB_PATH
    app.config["MAX_CONTENT_LENGTH"] = 64 * 1024  # rechaza envíos enormes
    app.logger.setLevel(logging.INFO)

    app.add_template_filter(estudiantes.ci_completo, "ci_completo")  # {{ est|ci_completo }}

    with closing(db.conectar(app.config["DB_PATH"])) as conn:
        db.inicializar(conn)

    def get_conn():
        if "conn" not in g:
            g.conn = db.conectar(app.config["DB_PATH"])
        return g.conn

    @app.teardown_appcontext
    def cerrar_conexion(_exc):
        conn = g.pop("conn", None)
        if conn is not None:
            conn.close()

    @app.context_processor
    def datos_comunes():
        hoy = date.today()
        nac_min, nac_max = validaciones.rango_fecha_nacimiento(hoy)
        dias = config.HORARIO_ACADEMICO["dias"]
        return {
            "en_horario": disponibilidad.en_horario_academico(),
            "umbral": config.UMBRAL_ASISTENCIA,
            "lim": config,
            "pat": validaciones.PATRONES_HTML,
            "hoy": hoy.isoformat(),
            "fecha_minima": config.FECHA_MINIMA_ASISTENCIA.isoformat(),
            "nacimiento_min": nac_min.isoformat(),
            "nacimiento_max": nac_max.isoformat(),
            # getDay() de JavaScript: domingo = 0 (en Python lunes = 0)
            "dias_no_academicos": [(d + 1) % 7 for d in range(7) if d not in dias],
        }

    # ---------- Inicio ----------
    @app.route("/")
    def inicio():
        total = len(estudiantes.listar_estudiantes(get_conn()))
        return render_template("inicio.html", total_estudiantes=total)

    # ---------- Lista de estudiantes ----------
    @app.route("/estudiantes")
    def pagina_estudiantes():
        return render_template("estudiantes.html",
                               lista=estudiantes.listar_estudiantes(get_conn()))

    # ---------- REQ-F01: registrar estudiante ----------
    @app.route("/estudiantes/nuevo", methods=["GET", "POST"])
    def pagina_nuevo_estudiante():
        conn = get_conn()
        valores = {}
        codigo_http = 200
        if request.method == "POST":
            valores = _valores_formulario(CAMPOS_ESTUDIANTE)
            try:
                est = estudiantes.registrar_estudiante(conn, **valores)
                flash(f"Estudiante {est['codigo']} registrado.", "ok")
                return redirect(url_for("pagina_estudiantes"))
            except ErrorValidacion as e:
                flash(str(e), "error")
                codigo_http = 400  # se vuelve a mostrar el formulario con lo escrito
        return render_template("nuevo_estudiante.html", v=valores), codigo_http

    # ---------- REQ-F05: editar estudiante ----------
    @app.route("/estudiantes/<codigo>/editar", methods=["GET", "POST"])
    def pagina_editar_estudiante(codigo):
        conn = get_conn()
        est = estudiantes.obtener_por_codigo(conn, codigo)
        if est is None:
            flash(f"No existe el estudiante con código {codigo}.", "error")
            return redirect(url_for("pagina_estudiantes"))

        valores = {c: ("" if est[c] is None else est[c]) for c in CAMPOS_ESTUDIANTE}
        codigo_http = 200
        if request.method == "POST":
            valores = _valores_formulario(CAMPOS_ESTUDIANTE)
            valores["codigo"] = est["codigo"]  # el código no se modifica
            try:
                estudiantes.actualizar_estudiante(conn, **valores)
                flash("Datos del estudiante actualizados.", "ok")
                return redirect(url_for("pagina_historial", codigo=est["codigo"]))
            except ErrorValidacion as e:
                flash(str(e), "error")
                codigo_http = 400
        return render_template("editar_estudiante.html", est=est, v=valores), codigo_http

    # ---------- REQ-F02: registrar asistencia ----------
    @app.route("/asistencia", methods=["GET", "POST"])
    def pagina_asistencia():
        conn = get_conn()
        valores = {}
        codigo_http = 200
        if request.method == "POST":
            valores = _valores_formulario(("codigo", "fecha", "estado", "observacion"))
            valores["sobrescribir"] = request.form.get("sobrescribir") == "on"
            try:
                r = registro_asistencia.registrar_asistencia(conn, **valores)
                flash(f"Asistencia {r['accion']}: {r['codigo']} - {r['fecha']} - {r['estado']}.", "ok")
                return redirect(url_for("pagina_asistencia"))
            except (ErrorValidacion, ErrorNoEncontrado) as e:
                flash(str(e), "error")
                codigo_http = 400
        return render_template(
            "asistencia.html",
            lista=estudiantes.listar_estudiantes(conn),
            estados=config.ESTADOS_VALIDOS,
            v=valores,
        ), codigo_http

    # ---------- REQ-F03 + REQ-F04: historial y porcentaje de un estudiante ----------
    @app.route("/historial/<codigo>")
    def pagina_historial(codigo):
        conn = get_conn()
        desde = request.args.get("desde", "")
        hasta = request.args.get("hasta", "")
        try:
            registros = historial.consultar_historial(conn, codigo, desde, hasta)
            resumen = calculo_porcentaje.calcular_porcentaje(conn, codigo, desde, hasta)
        except ErrorNoEncontrado as e:
            flash(str(e), "error")
            return redirect(url_for("pagina_estudiantes"))
        except ErrorValidacion as e:
            # filtro incorrecto: se avisa y se muestra el historial completo
            flash(str(e), "error")
            desde = hasta = ""
            registros = historial.consultar_historial(conn, codigo)
            resumen = calculo_porcentaje.calcular_porcentaje(conn, codigo)
        est = estudiantes.obtener_por_codigo(conn, codigo)
        return render_template("historial.html", est=est, registros=registros,
                               resumen=resumen, desde=desde, hasta=hasta)

    # ---------- REQ-F04: porcentaje de todos ----------
    @app.route("/porcentajes")
    def pagina_porcentajes():
        conn = get_conn()
        filas = []
        for est in estudiantes.listar_estudiantes(conn):
            resumen = calculo_porcentaje.calcular_porcentaje(conn, est["codigo"])
            filas.append({"est": est, "resumen": resumen})
        return render_template("porcentajes.html", filas=filas)

    # ---------- Requisitos del sistema ----------
    @app.route("/requisitos")
    def pagina_requisitos():
        return render_template("requisitos.html",
                               funcionales=requisitos.FUNCIONALES,
                               no_funcionales=requisitos.NO_FUNCIONALES,
                               usabilidad=requisitos.USABILIDAD,
                               dominio=requisitos.DOMINIO)

    # ---------- REQ-NF02: salud del sistema ----------
    @app.route("/salud")
    def salud():
        try:
            info = disponibilidad.verificar_salud(get_conn())
        except sqlite3.Error as exc:
            app.logger.error("Fallo al comprobar la base de datos: %s", exc)
            info = {
                "estado": "error",
                "aplicacion": True,
                "base_datos": False,
                "tiempo_respuesta_ms": None,
                "error": str(exc),
            }
        return jsonify(info), (200 if info["estado"] == "ok" else 503)

    # ---------- Errores generales (REQ-NF03) ----------
    @app.errorhandler(sqlite3.Error)
    def error_base_datos(_e):
        return render_template(
            "error.html",
            mensaje="No se pudo acceder a la base de datos. Intente de nuevo en unos segundos."), 503

    @app.errorhandler(404)
    def no_encontrado(_e):
        return render_template("error.html", mensaje="La página solicitada no existe."), 404

    @app.errorhandler(413)
    def demasiado_grande(_e):
        return render_template("error.html", mensaje="Los datos enviados son demasiado grandes."), 413

    return app
