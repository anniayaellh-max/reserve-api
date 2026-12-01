"""Registro de Trabajadores en un negocio existente.

Seguridad: el rol NO lo decide el cliente. Esta ruta siempre crea rol 'Trabajador'
con estado 'Inactivo'; solo un Administrador de ese negocio puede activarlo
(PATCH /api/usuarios/<id>/estado). Asi nadie puede unirse a un negocio ajeno sin aprobacion.
"""
import sqlite3

from flask import Blueprint, current_app, jsonify, request
from werkzeug.security import generate_password_hash

from .auth import CORREO_RE, error, texto
from .db import get_db

bp = Blueprint("registro", __name__, url_prefix="/api/auth")


@bp.get("/negocios")
def negocios():
    """Lista publica minima (solo id y nombre) para elegir negocio al registrarse."""
    filas = get_db().execute("SELECT id_negocio, nombre FROM negocio ORDER BY nombre").fetchall()
    return jsonify([dict(f) for f in filas])


@bp.post("/registro-trabajador")
def registro_trabajador():
    datos = request.get_json(silent=True) or {}
    nombre, rut, correo = texto(datos, "nombre"), texto(datos, "rut", 15), texto(datos, "correo", 254)
    contrasena, id_negocio = datos.get("contrasena"), datos.get("id_negocio")

    if nombre is None or rut is None or correo is None or not isinstance(id_negocio, int):
        return error("Faltan datos obligatorios o no son válidos", 400)
    correo = correo.lower()
    if not CORREO_RE.match(correo):
        return error("El correo no es válido", 400)
    if not isinstance(contrasena, str) or not 8 <= len(contrasena) <= 128:
        return error("La contraseña debe tener entre 8 y 128 caracteres", 400)

    db = get_db()
    if db.execute("SELECT 1 FROM negocio WHERE id_negocio = ?", (id_negocio,)).fetchone() is None:
        return error("Negocio no encontrado", 404)
    try:
        db.execute(
            "INSERT INTO usuario (id_negocio, nombre, rut, correo, contrasena, rol, estado) "
            "VALUES (?, ?, ?, ?, ?, 'Trabajador', 'Inactivo')",
            (id_negocio, nombre, rut, correo, generate_password_hash(contrasena)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return error("No se pudo registrar con esos datos", 409)

    current_app.logger.info("Registro de trabajador pendiente en negocio %s", id_negocio)
    return jsonify({"mensaje": "Cuenta creada. Un administrador debe activarla para que puedas ingresar."}), 201
