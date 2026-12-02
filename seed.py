"""Reinicia la base de datos con el esquema y datos de prueba (contrasenas con hash).

Uso: python seed.py   (borra y vuelve a crear la base indicada en DATABASE_PATH)
"""
import os
import secrets
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DB_PATH = BASE_DIR / os.environ.get("DATABASE_PATH", "truereserve.db")

if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
conn.executescript((BASE_DIR / "schema.sql").read_text(encoding="utf-8"))
cur = conn.cursor()

cur.execute(
    "INSERT INTO negocio (nombre, rubro, ubicacion, telefono) VALUES (?, ?, ?, ?)",
    ("Cabañas y Paseos San Antonio", "Turismo", "San Antonio", "+56912345678"),
)
negocio = cur.lastrowid

# Las contrasenas demo NO van en el codigo: se leen del .env (que no se sube a GitHub).
# Si no estan definidas, se genera una aleatoria y se muestra solo en esta terminal.
def clave_demo(variable):
    return os.environ.get(variable) or secrets.token_urlsafe(12)


clave_admin = clave_demo("DEMO_ADMIN_PASSWORD")
clave_trabajador = clave_demo("DEMO_TRABAJADOR_PASSWORD")

for nombre, rut, correo, clave, rol in [
    ("Camila Soto", "18.456.789-2", "admin@truereserve.cl", clave_admin, "Administrador"),
    ("Diego Rojas", "19.123.456-7", "trabajador@truereserve.cl", clave_trabajador, "Trabajador"),
]:
    cur.execute(
        """INSERT INTO usuario (id_negocio, nombre, rut, correo, contrasena, rol, estado)
           VALUES (?, ?, ?, ?, ?, ?, 'Activo')""",
        (negocio, nombre, rut, correo, generate_password_hash(clave), rol),
    )


def espacio(codigo, capacidad, precio):
    cur.execute(
        """INSERT INTO espacio (id_negocio, nombre_codigo, capacidad, precio_referencia, estado_disponibilidad)
           VALUES (?, ?, ?, ?, 'Disponible')""",
        (negocio, codigo, capacidad, precio),
    )
    return cur.lastrowid


for codigo, capacidad, precio, dormitorios in [("CAB-01", 4, 65000, 2), ("CAB-02", 6, 85000, 3), ("CAB-03", 2, 45000, 1)]:
    cur.execute("INSERT INTO cabana VALUES (?, ?)", (espacio(codigo, capacidad, precio), dormitorios))

for codigo, capacidad, precio, duracion, horario in [("LAN-01", 6, 25000, "1 h 30 min", "11:00"), ("LAN-02", 10, 18000, "45 min", "15:30")]:
    cur.execute("INSERT INTO paseo_bote_lancha VALUES (?, ?, ?)", (espacio(codigo, capacidad, precio), duracion, horario))

conn.commit()
conn.close()
print(f"Base reiniciada en {DB_PATH.name}")
print("Usuarios demo creados: admin@truereserve.cl y trabajador@truereserve.cl")
if not os.environ.get("DEMO_ADMIN_PASSWORD") or not os.environ.get("DEMO_TRABAJADOR_PASSWORD"):
    print("Contrasenas generadas (guardalas, no se vuelven a mostrar):")
    print(f"  admin@truereserve.cl      -> {clave_admin}")
    print(f"  trabajador@truereserve.cl -> {clave_trabajador}")
