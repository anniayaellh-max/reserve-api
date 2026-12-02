"""Punto de entrada para Vercel (busca una variable llamada `app` en index.py).

En Vercel solo /tmp permite escribir, y su contenido se borra cuando la funcion
se apaga. Por eso, al arrancar, si la base SQLite no existe se crea con seed.py
(esquema + datos de prueba). Es una base de PRUEBA: los datos se reinician.
En local se sigue usando `flask --app app run` con truereserve.db.
"""
import os
import runpy
from pathlib import Path

from app import create_app

BASE_DIR = Path(__file__).resolve().parent

if os.environ.get("VERCEL"):
    os.environ.setdefault("DATABASE_PATH", "/tmp/truereserve.db")

if not (BASE_DIR / os.environ.get("DATABASE_PATH", "truereserve.db")).exists():
    runpy.run_path(str(BASE_DIR / "seed.py"), run_name="__main__")

app = create_app()
