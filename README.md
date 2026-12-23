# Sistema Académico con Flask y Turso

## Archivos
- `app.py`: aplicación Flask y conexión a Turso.
- `templates/index.html`: interfaz web.
- `requirements.txt`: dependencias.

## Ejecutar localmente
1. Instala dependencias: `pip install -r requirements.txt`
2. Configura las variables de entorno `TURSO_DATABASE_URL` y `TURSO_AUTH_TOKEN`.
3. Ejecuta: `python app.py`
4. Abre `http://127.0.0.1:5000`.

## Publicar en Render
- Build Command: `pip install -r requirements.txt`
- Start Command: `gunicorn app:app`
- En Environment, agrega:
  - `TURSO_DATABASE_URL`: la URL `libsql://...` de tu base.
  - `TURSO_AUTH_TOKEN`: el token generado en Turso.
  - `FLASK_SECRET_KEY`: una clave larga y aleatoria.

No subas tokens ni contraseñas a GitHub. Si un token se publica por accidente, revócalo y genera uno nuevo.

La aplicación crea la tabla `estudiantes` automáticamente al iniciar. Los estudiantes con promedio de 4 a menos de 7 quedan como `Pendiente` hasta registrar su nota de recuperación.
