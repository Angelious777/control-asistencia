"""Interfaz web (Flask). Solo conecta formularios con los módulos del núcleo."""
import os
from contextlib import closing
from datetime import date

from flask import Flask, flash, g, jsonify, redirect, render_template, request, url_for

from . import (calculo_porcentaje, config, db, disponibilidad, estudiantes,
               historial, registro_asistencia)
from .errores import ErrorNoEncontrado, ErrorValidacion


def create_app(db_path=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("ASISTENCIA_SECRET", "cambiar-en-produccion")
    app.config["DB_PATH"] = db_path or config.DB_PATH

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
        return {"en_horario": disponibilidad.en_horario_academico(),
                "umbral": config.UMBRAL_ASISTENCIA}

    # ---------- Inicio ----------
    @app.route("/")
    def inicio():
        total = len(estudiantes.listar_estudiantes(get_conn()))
        return render_template("inicio.html", total_estudiantes=total)

    # ---------- RF1: estudiantes ----------
    @app.route("/estudiantes", methods=["GET", "POST"])
    def pagina_estudiantes():
        conn = get_conn()
        if request.method == "POST":
            try:
                est = estudiantes.registrar_estudiante(
                    conn,
                    request.form.get("codigo"),
                    request.form.get("nombres"),
                    request.form.get("apellidos"),
                )
                flash(f"Estudiante {est['codigo']} registrado.", "ok")
            except ErrorValidacion as e:
                flash(str(e), "error")
            return redirect(url_for("pagina_estudiantes"))
        return render_template("estudiantes.html", lista=estudiantes.listar_estudiantes(conn))

    # ---------- RF2: registrar asistencia ----------
    @app.route("/asistencia", methods=["GET", "POST"])
    def pagina_asistencia():
        conn = get_conn()
        if request.method == "POST":
            try:
                r = registro_asistencia.registrar_asistencia(
                    conn,
                    request.form.get("codigo"),
                    request.form.get("fecha"),
                    request.form.get("estado"),
                    request.form.get("observacion", ""),
                    sobrescribir=request.form.get("sobrescribir") == "on",
                )
                flash(f"Asistencia {r['accion']}: {r['codigo']} - {r['fecha']} - {r['estado']}.", "ok")
            except (ErrorValidacion, ErrorNoEncontrado) as e:
                flash(str(e), "error")
            return redirect(url_for("pagina_asistencia"))
        return render_template(
            "asistencia.html",
            lista=estudiantes.listar_estudiantes(conn),
            estados=config.ESTADOS_VALIDOS,
            hoy=date.today().isoformat(),
        )

    # ---------- RF3 + RF4: historial y porcentaje de un estudiante ----------
    @app.route("/historial/<codigo>")
    def pagina_historial(codigo):
        conn = get_conn()
        desde = request.args.get("desde", "")
        hasta = request.args.get("hasta", "")
        try:
            registros = historial.consultar_historial(conn, codigo, desde, hasta)
            resumen = calculo_porcentaje.calcular_porcentaje(conn, codigo, desde, hasta)
        except (ErrorValidacion, ErrorNoEncontrado) as e:
            flash(str(e), "error")
            return redirect(url_for("pagina_estudiantes"))
        est = estudiantes.obtener_por_codigo(conn, codigo)
        return render_template("historial.html", est=est, registros=registros,
                               resumen=resumen, desde=desde, hasta=hasta)

    # ---------- RF4: porcentaje de todos ----------
    @app.route("/porcentajes")
    def pagina_porcentajes():
        conn = get_conn()
        filas = []
        for est in estudiantes.listar_estudiantes(conn):
            resumen = calculo_porcentaje.calcular_porcentaje(conn, est["codigo"])
            filas.append({"est": est, "resumen": resumen})
        return render_template("porcentajes.html", filas=filas)

    # ---------- RNF2: salud del sistema ----------
    @app.route("/salud")
    def salud():
        info = disponibilidad.verificar_salud(get_conn())
        return jsonify(info), (200 if info["estado"] == "ok" else 503)

    return app
