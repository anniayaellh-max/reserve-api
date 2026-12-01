import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify
from werkzeug.exceptions import HTTPException

from . import db

BASE_DIR = Path(__file__).resolve().parent.parent


def create_app():
    load_dotenv(BASE_DIR / ".env")
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
    app.config["DATABASE_PATH"] = str(
        BASE_DIR / os.environ.get("DATABASE_PATH", "truereserve.db")
    )
    app.teardown_appcontext(db.close_db)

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