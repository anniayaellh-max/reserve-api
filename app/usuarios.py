"""Gestion de trabajadores del negocio (HU-07). Solo Administrador."""
import sqlite3

from flask import Blueprint, current_app, g, jsonify, request
from werkzeug.security import generate_password_hash

from .auth import CORREO_RE, error, rol_requerido, texto
from .db import get_db

bp = Blueprint("usuarios", __name__, url_prefix="/api/usuarios")

COLUMNAS = "id_usuario, nombre, rut, correo, rol, estado"


@bp.get("")
@rol_requerido("Administrador")
def listar():
    filas = get_db().execute(
        f"SELECT {COLUMNAS} FROM usuario WHERE id_negocio = ? ORDER BY nombre", (g.usuario["id_negocio"],)
    ).fetchall()
    return jsonify([dict(f) for f in filas])


@bp.post("")
@rol_requerido("Administrador")
def crear():
    datos = request.get_json(silent=True) or {}
    nombre, rut, correo = texto(datos, "nombre"), texto(datos, "rut", 15), texto(datos, "correo", 254)
    rol, contrasena = datos.get("rol"), datos.get("contrasena")
    if nombre is None or rut is None or correo is None or rol not in ("Administrador", "Trabajador"):
        return error("Completa nombre, RUT, correo y rol válidos", 400)
    if not CORREO_RE.match(correo.lower()):
        return error("El correo no es válido", 400)
    if not isinstance(contrasena, str) or not 8 <= len(contrasena) <= 128:
        return error("La contraseña debe tener entre 8 y 128 caracteres", 400)

    db = get_db()
    try:
        db.execute(
            """INSERT INTO usuario (id_negocio, nombre, rut, correo, contrasena, rol, estado)
               VALUES (?, ?, ?, ?, ?, ?, 'Activo')""",
            (g.usuario["id_negocio"], nombre, rut, correo.lower(), generate_password_hash(contrasena), rol),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return error("Ya existe un usuario con ese correo o RUT", 409)
    current_app.logger.info("Usuario creado por admin %s", g.usuario["id_usuario"])
    return jsonify({"mensaje": "Usuario creado"}), 201


def usuario_editable(id_usuario):
    """Devuelve (usuario, None) o (None, respuesta_error). Bloquea modificar la propia cuenta."""
    if id_usuario == g.usuario["id_usuario"]:
        return None, error("No puedes modificar tu propia cuenta principal", 400)
    usuario = get_db().execute(
        "SELECT id_usuario FROM usuario WHERE id_usuario = ? AND id_negocio = ?",
        (id_usuario, g.usuario["id_negocio"]),
    ).fetchone()
    if usuario is None:
        return None, error("Usuario no encontrado", 404)
    return usuario, None


@bp.patch("/<int:id_usuario>/estado")
@rol_requerido("Administrador")
def cambiar_estado(id_usuario):
    estado = (request.get_json(silent=True) or {}).get("estado")
    if estado not in ("Activo", "Inactivo"):
        return error("Estado inválido", 400)
    _, falla = usuario_editable(id_usuario)
    if falla:
        return falla
    db = get_db()
    db.execute("UPDATE usuario SET estado = ? WHERE id_usuario = ?", (estado, id_usuario))
    db.commit()
    return jsonify({"mensaje": "Estado actualizado"})


@bp.delete("/<int:id_usuario>")
@rol_requerido("Administrador")
def eliminar(id_usuario):
    _, falla = usuario_editable(id_usuario)
    if falla:
        return falla
    db = get_db()
    if db.execute("SELECT 1 FROM reserva WHERE id_usuario = ? LIMIT 1", (id_usuario,)).fetchone():
        return error("Tiene reservas registradas (trazabilidad): desactívalo en vez de eliminarlo", 409)
    db.execute("DELETE FROM usuario WHERE id_usuario = ?", (id_usuario,))
    db.commit()
    return jsonify({"mensaje": "Usuario eliminado"})
