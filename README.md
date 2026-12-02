# True-Reserve API (Flask + SQLite)

```powershell
uv venv; .venv\Scripts\activate          # o: python -m venv .venv
pip install -r requirements.txt
copy .env.example .env                    # y cambia SECRET_KEY
python seed.py                            # crea truereserve.db con datos de prueba
flask --app app run                       # http://localhost:5000
```

Usuarios demo: `admin@truereserve.cl` y `trabajador@truereserve.cl`. Sus contraseñas se
definen en `.env` (`DEMO_ADMIN_PASSWORD`, `DEMO_TRABAJADOR_PASSWORD`), que no se sube a GitHub.
Si no se definen, `seed.py` genera contraseñas aleatorias y las muestra una sola vez en la terminal.

| Método | Ruta | Acceso |
|---|---|---|
| POST | /api/auth/registro, /api/auth/login, /api/auth/logout | público |
| GET | /api/auth/yo | sesión |
| GET | /api/publico/espacios | público (visitante) |
| GET, POST | /api/espacios | sesión |
| DELETE | /api/espacios/:id | sesión |
| POST | /api/espacios/:id/checkin, /api/espacios/:id/checkout | sesión |
| PATCH | /api/reservas/:id | sesión |
| GET, POST | /api/usuarios | Administrador |
| PATCH, DELETE | /api/usuarios/:id/estado, /api/usuarios/:id | Administrador |

El negocio, el usuario y el rol salen siempre de la sesión (`g.usuario`), nunca del cliente.

## Despliegue en Vercel

Proyecto de Vercel con este repositorio (Vercel detecta Flask por `requirements.txt`
y usa la variable `app` de `index.py`). No requiere Build/Start Command.

Variables de entorno: `SECRET_KEY` (texto largo aleatorio), `DEMO_ADMIN_PASSWORD`,
`DEMO_TRABAJADOR_PASSWORD` y `COOKIE_SECURE=1`.

**Base de datos de prueba:** en Vercel la base SQLite se crea en `/tmp` con `seed.py`
cada vez que la función arranca, así que los datos se reinician. A futuro se puede
migrar a PostgreSQL cambiando la conexión en `app/db.py`.
