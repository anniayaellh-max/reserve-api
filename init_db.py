import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "truereserve.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

def crear_base_de_datos():
    sql_script = SCHEMA_PATH.read_text(encoding="utf-8")

    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(sql_script)
        conn.commit()

    print(f"Base de datos creada en: {DB_PATH}")

if __name__ == "__main__":
    crear_base_de_datos()