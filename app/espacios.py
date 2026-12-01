"""Tablero de espacios: listado, alta/baja, check-in, check-out y edicion de reservas (HU-02 a HU-06).

El negocio y el usuario responsable salen siempre de g.usuario (la sesion), nunca del cliente.
"""
from datetime import datetime

from flask import Blueprint, g, jsonify, request

from .auth import error, rol_requerido, texto
from .db import get_db

bp = Blueprint("espacios", __name__, url_prefix="/api")

SQL_ESPACIOS = """
    SELECT e.id_espacio, e.nombre_codigo, e.capacidad, e.precio_referencia, e.estado_disponibilidad,
           c.cantidad_dormitorios, p.duracion_viaje, p.horario_salida,
           CASE WHEN c.id_espacio IS NOT NULL THEN 'Cabana' ELSE 'Paseo' END AS tipo
    FROM espacio e
    LEFT JOIN cabana c ON c.id_espacio = e.id_espacio
    LEFT JOIN paseo_bote_lancha p ON p.id_espacio = e.id_espacio
    WHERE e.id_negocio = ?
    ORDER BY e.nombre_codigo
"""


def ahora():
    return datetime.now().strftime("%Y-%m-%d %H:%M")


def entero(datos, campo, maximo=1_000_000_000):
    valor = datos.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, int) or not 0 < valor <= maximo:
        return None
    return valor


def espacio_del_negocio(id_espacio):
    return get_db().execute(
        "SELECT * FROM espacio WHERE id_espacio = ? AND id_negocio = ?",
        (id_espacio, g.usuario["id_negocio"]),
    ).fetchone()


def datos_cliente(datos):
    """Valida los datos basicos del cliente; devuelve una tupla o None."""
    nombre, telefono = texto(datos, "nombre_cliente"), texto(datos, "telefono_cliente", 30)
    personas = entero(datos, "cantidad_personas", 1000)
    if nombre is None or telefono is None or personas is None:
        return None
    return nombre, telefono, personas


@bp.get("/espacios")
@rol_requerido()
def listar():
    db = get_db()
    espacios = []
    for fila in db.execute(SQL_ESPACIOS, (g.usuario["id_negocio"],)).fetchall():
        espacio = dict(fila)
        reserva = db.execute(
            """SELECT r.*, u.nombre AS registrado_por FROM reserva r
               JOIN usuario u ON u.id_usuario = r.id_usuario
               WHERE r.id_espacio = ? ORDER BY r.id_reserva DESC LIMIT 1""",
            (espacio["id_espacio"],),
        ).fetchone()
        espacio["reserva"] = dict(reserva) if reserva else None
        espacios.append(espacio)
    return jsonify(espacios)


@bp.get("/publico/espacios")
def publico():
    """Vista de visitante: solo disponibilidad, sin datos de clientes."""
    db = get_db()
    negocio = db.execute("SELECT id_negocio FROM negocio ORDER BY id_negocio LIMIT 1").fetchone()
    if negocio is None:
        return jsonify([])
    return jsonify([dict(f) for f in db.execute(SQL_ESPACIOS, (negocio["id_negocio"],)).fetchall()])


@bp.post("/espacios")
@rol_requerido()
def crear():
    datos = request.get_json(silent=True) or {}
    tipo = datos.get("tipo")
    nombre = texto(datos, "nombre_codigo", 30)
    capacidad, precio = entero(datos, "capacidad", 1000), entero(datos, "precio_referencia")
    if nombre is None or capacidad is None or precio is None or tipo not in ("Cabana", "Paseo"):
        return error("Completa todos los campos con valores válidos", 400)

    if tipo == "Cabana":
        dormitorios = entero(datos, "cantidad_dormitorios", 50)
        if dormitorios is None:
            return error("Indica la cantidad de dormitorios", 400)
    else:
        duracion, horario = texto(datos, "duracion_viaje", 30), texto(datos, "horario_salida", 10)
        if duracion is None or horario is None:
            return error("Indica duración y horario de salida", 400)

    db = get_db()
    cur = db.execute(
        """INSERT INTO espacio (id_negocio, nombre_codigo, capacidad, precio_referencia, estado_disponibilidad)
           VALUES (?, ?, ?, ?, 'Disponible')""",
        (g.usuario["id_negocio"], nombre, capacidad, precio),
    )
    if tipo == "Cabana":
        db.execute("INSERT INTO cabana (id_espacio, cantidad_dormitorios) VALUES (?, ?)", (cur.lastrowid, dormitorios))
    else:
        db.execute(
            "INSERT INTO paseo_bote_lancha (id_espacio, duracion_viaje, horario_salida) VALUES (?, ?, ?)",
            (cur.lastrowid, duracion, horario),
        )
    db.commit()
    return jsonify({"id_espacio": cur.lastrowid}), 201


@bp.delete("/espacios/<int:id_espacio>")
@rol_requerido("Administrador")
def eliminar(id_espacio):
    espacio = espacio_del_negocio(id_espacio)
    if espacio is None:
        return error("Espacio no encontrado", 404)
    if espacio["estado_disponibilidad"] == "Ocupado":
        return error("Haz check-out antes de eliminar el espacio", 409)
    db = get_db()
    for tabla in ("reserva", "cabana", "paseo_bote_lancha", "espacio"):
        db.execute(f"DELETE FROM {tabla} WHERE id_espacio = ?", (id_espacio,))  # nombres de tabla fijos
    db.commit()
    return jsonify({"mensaje": "Espacio eliminado"})


@bp.post("/espacios/<int:id_espacio>/checkin")
@rol_requerido()
def checkin(id_espacio):
    cliente = datos_cliente(request.get_json(silent=True) or {})
    if cliente is None:
        return error("Completa nombre, teléfono y cantidad de personas", 400)
    espacio = espacio_del_negocio(id_espacio)
    if espacio is None:
        return error("Espacio no encontrado", 404)
    if espacio["estado_disponibilidad"] != "Disponible":
        return error("El espacio ya está ocupado", 409)
    if cliente[2] > espacio["capacidad"]:
        return error("La cantidad de personas supera la capacidad", 400)

    db = get_db()
    db.execute(
        """INSERT INTO reserva (id_espacio, id_usuario, nombre_cliente, telefono_cliente, cantidad_personas,
                                fecha_estado_checkin, fecha_estado_checkout, estado_reserva)
           VALUES (?, ?, ?, ?, ?, ?, NULL, 'Activa')""",
        (id_espacio, g.usuario["id_usuario"], *cliente, ahora()),
    )
    db.execute("UPDATE espacio SET estado_disponibilidad = 'Ocupado' WHERE id_espacio = ?", (id_espacio,))
    db.commit()
    return jsonify({"mensaje": "Check-in registrado"}), 201


@bp.post("/espacios/<int:id_espacio>/checkout")
@rol_requerido()
def checkout(id_espacio):
    if espacio_del_negocio(id_espacio) is None:
        return error("Espacio no encontrado", 404)
    db = get_db()
    db.execute(
        """UPDATE reserva SET fecha_estado_checkout = ?, estado_reserva = 'Finalizada'
           WHERE id_espacio = ? AND estado_reserva = 'Activa'""",
        (ahora(), id_espacio),
    )
    db.execute("UPDATE espacio SET estado_disponibilidad = 'Disponible' WHERE id_espacio = ?", (id_espacio,))
    db.commit()
    return jsonify({"mensaje": "Check-out registrado"})


@bp.patch("/reservas/<int:id_reserva>")
@rol_requerido()
def editar_reserva(id_reserva):
    cliente = datos_cliente(request.get_json(silent=True) or {})
    if cliente is None:
        return error("Completa nombre, teléfono y cantidad de personas", 400)
    db = get_db()
    cur = db.execute(
        """UPDATE reserva SET nombre_cliente = ?, telefono_cliente = ?, cantidad_personas = ?
           WHERE id_reserva = ? AND id_espacio IN (SELECT id_espacio FROM espacio WHERE id_negocio = ?)""",
        (*cliente, id_reserva, g.usuario["id_negocio"]),
    )
    db.commit()
    if cur.rowcount == 0:
        return error("Reserva no encontrada", 404)
    return jsonify({"mensaje": "Reserva actualizada"})
