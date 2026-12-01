import re
import sqlite3
from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

bp = Blueprint("auth", __name__, url_prefix="/api/auth")

CORREO_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Hash falso: se compara igual aunque el correo no exista, para no revelar qué correos están registrados.
HASH_FALSO = generate_password_hash("contrasena-falsa")


def error(mensaje, codigo):
    return jsonify({"error": mensaje}), codigo


def texto(datos, campo, maximo=100):
    valor = datos.get(campo)
    if not isinstance(valor, str):
        return None
    valor = valor.strip()
    if not valor or len(valor) > maximo:
        return None
    return valor


@bp.before_app_request
def cargar_usuario():
    """En cada petición busca al usuario de la sesión en la base de datos (rol y estado siempre actuales)."""
    g.usuario = None
    id_usuario = session.get("id_usuario")
    if id_usuario is None:
        return
    usuario = get_db().execute(
        "SELECT id_usuario, id_negocio, nombre, correo, rol, estado FROM usuario WHERE id_usuario = ?",
        (id_usuario,),
    ).fetchone()
    if usuario is None or usuario["estado"] != "Activo":
        session.clear()
        return
    g.usuario = usuario


def rol_requerido(*roles):
    """Protege una ruta. Sin roles: basta con haber iniciado sesión."""
    def decorador(vista):
        @wraps(vista)
        def envoltura(*args, **kwargs):
            if g.usuario is None:
                return error("Debes iniciar sesión", 401)
            if roles and g.usuario["rol"] not in roles:
                current_app.logger.warning(
                    "Acceso denegado: usuario %s a %s", g.usuario["id_usuario"], request.path
                )
                return error("No tienes permiso para esta acción", 403)
            return vista(*args, **kwargs)
        return envoltura
    return decorador


@bp.post("/registro")
def registro():
    datos = request.get_json(silent=True) or {}
    campos = {c: texto(datos, c) for c in
              ("negocio_nombre", "rubro", "ubicacion", "telefono", "nombre", "rut", "correo")}
    contrasena = datos.get("contrasena")

    if any(valor is None for valor in campos.values()):
        return error("Faltan datos obligatorios o no son válidos", 400)
    correo = campos["correo"].lower()
    if not CORREO_RE.match(correo):
        return error("El correo no es válido", 400)
    if not isinstance(contrasena, str) or not 8 <= len(contrasena) <= 128:
        return error("La contraseña debe tener entre 8 y 128 caracteres", 400)

    db = get_db()
    try:
        cur = db.execute(
            "INSERT INTO negocio (nombre, rubro, ubicacion, telefono) VALUES (?, ?, ?, ?)",
            (campos["negocio_nombre"], campos["rubro"], campos["ubicacion"], campos["telefono"]),
        )
        db.execute(
            "INSERT INTO usuario (id_negocio, nombre, rut, correo, contrasena, rol, estado) "
            "VALUES (?, ?, ?, ?, ?, 'Administrador', 'Activo')",
            (cur.lastrowid, campos["nombre"], campos["rut"], correo, generate_password_hash(contrasena)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        db.rollback()
        return error("No se pudo registrar con esos datos", 409)

    current_app.logger.info("Registro nuevo: negocio %s", cur.lastrowid)
    return jsonify({"mensaje": "Cuenta creada"}), 201


@bp.post("/login")
def login():
    datos = request.get_json(silent=True) or {}
    correo = texto(datos, "correo", 254)
    contrasena = datos.get("contrasena")
    if correo is None or not isinstance(contrasena, str):
        return error("Correo o contraseña incorrectos", 401)

    usuario = get_db().execute(
        "SELECT id_usuario, id_negocio, nombre, correo, rol, estado, contrasena "
        "FROM usuario WHERE correo = ?",
        (correo.lower(),),
    ).fetchone()

    hash_guardado = usuario["contrasena"] if usuario else HASH_FALSO
    valida = check_password_hash(hash_guardado, contrasena)
    if usuario is None or not valida:
        current_app.logger.warning("Login fallido desde %s", request.remote_addr)
        return error("Correo o contraseña incorrectos", 401)
    if usuario["estado"] != "Activo":
        current_app.logger.warning("Login bloqueado (cuenta inactiva): usuario %s", usuario["id_usuario"])
        return error("La cuenta está desactivada. Contacta al administrador", 403)

    session.clear()
    session["id_usuario"] = usuario["id_usuario"]
    current_app.logger.info("Login correcto: usuario %s", usuario["id_usuario"])
    return jsonify({
        "id_usuario": usuario["id_usuario"],
        "nombre": usuario["nombre"],
        "rol": usuario["rol"],
    })


@bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"mensaje": "Sesión cerrada"})


@bp.get("/yo")
@rol_requerido()
def yo():
    return jsonify({
        "id_usuario": g.usuario["id_usuario"],
        "nombre": g.usuario["nombre"],
        "correo": g.usuario["correo"],
        "rol": g.usuario["rol"],
        "id_negocio": g.usuario["id_negocio"],
    })


@bp.get("/solo-admin")   # ruta de prueba para el control de roles; la borraremos después
@rol_requerido("Administrador")
def solo_admin():
    return jsonify({"mensaje": "Eres administrador"})
