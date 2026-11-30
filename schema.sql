PRAGMA foreing_keys = ON;
CREATE TABLE IF NOT EXISTS negocio(
    id_negocio INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    rubro TEXT NOT NULL,
    ubicacion TEXT NOT NULL,
    telefono TEXT NOT NULL
);

CREATE TABlE IF NOT EXISTS usuario (
    id_usuario INTEGER PRIMARY KEY AUTOINCREMENT,
    id_negocio INTEGER NOT NULL,
    nombre TEXT NOT NULL,
    rut TEXT NOT NULL UNIQUE,
    correo TEXT NOT NULL UNIQUE,
    contrasena TEXT NOT NULL,
    rol TEXT NOT NULL,
    estado TEXT NOT NULL,
    FOREING KEY (id_negocio) REFERENCES negocio(id_negocio)
);

CREATE TABLE IF NOT EXISTS espacio (
    id_espacio INTEGER PRIMARY KEY AUTOINCREMENT,
    id_negocio INTEGER NOT NULL,
    nombre_codigo TEXT NOT NULL,
    capacidad INTEGER NOT NULL,
    precio_referencia INTEGER NOT NULL,
    estado_disponibilidad TEXT NOT NULL,
    FOREIGN KEY (id_negocio) REFERENCES negocio(id_negocio)
);

CREATE TABLE IF NOT EXISTS cabana (
    id_espacio INTEGER PRIMARY KEY,
    cantidad_dormitorios INTEGER NOT NULL,
    FOREIGN KEY (id_espacio) REFERENCES espacio(id_espacio)
);

CREATE TABLE IF NOT EXISTS paseo_bote_lancha (
    id_espacio INTEGER PRIMARY KEY,
    duracion_viaje TEXT NOT NULL,
    horario_salida TEXT NOT NULL,
    FOREIGN KEY (id_espacio) REFERENCES espacio(id_espacio)
);

CREATE TABLE IF NOT EXISTS reserva (
    id_reserva INTEGER PRIMARY KEY AUTOINCREMENT,
    id_espacio INTEGER NOT NULL,
    id_usuario INTEGER NOT NULL,
    nombre_cliente TEXT NOT NULL,
    telefono_cliente TEXT NOT NULL,
    cantidad_personas INTEGER NOT NULL,
    fecha_estado_checkin TEXT NOT NULL,
    fecha_estado_checkout TEXT NOT NULL,
    estado_reserva TEXT NOT NULL,
    FOREIGN KEY (id_espacio) REFERENCES espacio(id_espacio),
    FOREIGN KEY (id_usuario) REFERENCES usuario(id_usuario)
);