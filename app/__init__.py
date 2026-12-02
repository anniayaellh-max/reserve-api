import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from . import auth, db, espacios, registro, usuarios

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app():
    load_dotenv(BASE_DIR / ".env")
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
    app.config["DATABASE_PATH"] = str(
        BASE_DIR / os.environ.get("DATABASE_PATH", "truereserve.db")
    )
    app.teardown_appcontext(db.close_db)
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        # En Render (HTTPS) la cookie de sesion solo viaja cifrada: COOKIE_SECURE=1
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE") == "1",
    )
    app.register_blueprint(auth.bp)
    app.register_blueprint(espacios.bp)
    app.register_blueprint(usuarios.bp)
    app.register_blueprint(registro.bp)

    # Solo el frontend configurado puede llamar a la API con la cookie de sesion.
    origenes = os.environ.get("FRONTEND_ORIGIN", "http://localhost:3000").split(",")
    CORS(app, resources={r"/api/*": {"origins": origenes}}, supports_credentials=True)

    # Cabeceras de seguridad (OWASP ZAP). La API solo devuelve JSON, asi que la CSP
    # no permite cargar nada ni que sus respuestas se muestren dentro de un iframe.
    @app.after_request
    def cabeceras_seguridad(resp):
        resp.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Referrer-Policy"] = "no-referrer"
        return resp

    @app.get("/api/salud")
    def salud():
        return jsonify({"estado": "ok"})

    @app.errorhandler(HTTPException)
    def error_http(e):
        return jsonify({"error": e.name}), e.code

    @app.errorhandler(Exception)
    def error_inesperado(e):
        app.logger.exception("Error inesperado")
        return jsonify({"error": "Error interno del servidor"}), 500

    return app