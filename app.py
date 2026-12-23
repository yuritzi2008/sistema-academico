import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash
import libsql

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "cambia-esta-clave-en-produccion")

DATABASE_URL = os.environ.get("libsql://sistema-academico-yuritzi2008.aws-us-east-1.turso.io")
AUTH_TOKEN = os.environ.get("eyJhbGciOiJFZERTQSIsInR5cCI6IkpXVCJ9.eyJhIjoicnciLCJpYXQiOjE3OTc5ODM1OTgsImlkIjoiMDFhMmEwMmItMDgwMS03NTIyLTkxMTMtMjYxY2RlZmU0MmE2Iiwia2lkIjoiMU16dWlDeGdvRHE1UVprczJtNE9oWXlZeHVnQ1ZfeHRtZndNNTVYUmhlTSIsInJpZCI6IjU0ZWM2NTc3LTg1MjctNDBjNC1hMTllLTkzYmYxOTk0MGJjYyJ9.xbbKvPh0Q2OHgXj1xLINXtJHy0Byz_G6gLfCf8w8DLek4vFUctUDVSk709HoOCDj5l2qbcNCimaecJuHmbfrBw")


def get_connection():
    """Abre una conexión a Turso usando variables de entorno."""
    if not DATABASE_URL or not AUTH_TOKEN:
        raise RuntimeError(
            "Faltan TURSO_DATABASE_URL o TURSO_AUTH_TOKEN en las variables de entorno."
        )
    return libsql.connect(DATABASE_URL, auth_token=AUTH_TOKEN)


def init_db():
    """Crea la tabla automáticamente si todavía no existe."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombres TEXT NOT NULL,
                apellidos TEXT NOT NULL,
                medio_ciclo REAL NOT NULL,
                fin_ciclo REAL NOT NULL,
                asistencia REAL NOT NULL,
                promedio REAL NOT NULL,
                recuperacion REAL,
                resultado TEXT NOT NULL,
                detalle TEXT NOT NULL,
                creado_en TEXT NOT NULL
            )
        """)
        conn.commit()


def calcular_resultado(medio, fin, asistencia, recuperacion=None):
    promedio = round((medio + fin) / 2, 2)

    if asistencia < 75:
        return promedio, "Reprobado", "Por faltas"
    if promedio < 4:
        return promedio, "Reprobado", "Por notas"
    if promedio >= 7:
        return promedio, "Aprobado", "Aprobado directamente"
    if recuperacion is None:
        return promedio, "Pendiente", "Debe rendir recuperación"
    if recuperacion >= 7:
        return promedio, "Aprobado", "Aprobado por recuperación"
    return promedio, "Reprobado", "No alcanzó 7 en recuperación"


def numero_formulario(nombre, etiqueta, minimo, maximo):
    valor = request.form.get(nombre, "").strip()
    if not valor:
        raise ValueError(f"El campo {etiqueta} es obligatorio.")
    try:
        numero = float(valor.replace(",", "."))
    except ValueError:
        raise ValueError(f"{etiqueta} debe ser un número.")
    if not minimo <= numero <= maximo:
        raise ValueError(f"{etiqueta} debe estar entre {minimo} y {maximo}.")
    return numero


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        try:
            nombres = request.form.get("nombres", "").strip()
            apellidos = request.form.get("apellidos", "").strip()
            if not nombres or not apellidos:
                raise ValueError("Ingresa los nombres y apellidos del estudiante.")

            medio = numero_formulario("medio_ciclo", "La nota de medio ciclo", 0, 10)
            fin = numero_formulario("fin_ciclo", "La nota de fin de ciclo", 0, 10)
            asistencia = numero_formulario("asistencia", "La asistencia", 0, 100)

            recuperacion_texto = request.form.get("recuperacion", "").strip()
            recuperacion = None
            if recuperacion_texto:
                try:
                    recuperacion = float(recuperacion_texto.replace(",", "."))
                except ValueError:
                    raise ValueError("La nota de recuperación debe ser un número.")
                if not 0 <= recuperacion <= 10:
                    raise ValueError("La nota de recuperación debe estar entre 0 y 10.")

            promedio, resultado, detalle = calcular_resultado(
                medio, fin, asistencia, recuperacion
            )

            if asistencia >= 75 and 4 <= promedio < 7 and recuperacion is None:
                resultado = "Pendiente"
                detalle = "Debe ingresar la nota de recuperación"

            with get_connection() as conn:
                conn.execute("""
                    INSERT INTO estudiantes
                    (nombres, apellidos, medio_ciclo, fin_ciclo, asistencia,
                     promedio, recuperacion, resultado, detalle, creado_en)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    nombres, apellidos, medio, fin, asistencia, promedio,
                    recuperacion, resultado, detalle,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                ))
                conn.commit()

            flash("Estudiante guardado correctamente.", "success")
            return redirect(url_for("index"))

        except (ValueError, RuntimeError, Exception) as error:
            flash(f"No se pudo guardar: {error}", "error")

    try:
        with get_connection() as conn:
            filas = conn.execute("""
                SELECT id, nombres, apellidos, medio_ciclo, fin_ciclo,
                       asistencia, promedio, recuperacion, resultado, detalle
                FROM estudiantes
                ORDER BY id DESC
            """).fetchall()
        estudiantes = [dict(zip(
            ["id", "nombres", "apellidos", "medio_ciclo", "fin_ciclo",
             "asistencia", "promedio", "recuperacion", "resultado", "detalle"],
            fila
        )) for fila in filas]
        total = len(estudiantes)
        aprobados = sum(1 for e in estudiantes if e["resultado"] == "Aprobado")
        reprobados = sum(1 for e in estudiantes if e["resultado"] == "Reprobado")
        pendientes = sum(1 for e in estudiantes if e["resultado"] == "Pendiente")
        error_db = None
    except Exception as error:
        estudiantes = []
        total = aprobados = reprobados = pendientes = 0
        error_db = str(error)

    return render_template(
        "index.html", estudiantes=estudiantes, total=total,
        aprobados=aprobados, reprobados=reprobados,
        pendientes=pendientes, error_db=error_db
    )


@app.route("/recuperacion/<int:estudiante_id>", methods=["POST"])
def guardar_recuperacion(estudiante_id):
    try:
        recuperacion = numero_formulario(
            "recuperacion", "La nota de recuperación", 0, 10
        )
        with get_connection() as conn:
            fila = conn.execute("""
                SELECT medio_ciclo, fin_ciclo, asistencia
                FROM estudiantes WHERE id = ?
            """, (estudiante_id,)).fetchone()

            if not fila:
                raise ValueError("No se encontró el estudiante.")

            medio, fin, asistencia = fila
            promedio, resultado, detalle = calcular_resultado(
                medio, fin, asistencia, recuperacion
            )

            conn.execute("""
                UPDATE estudiantes
                SET recuperacion = ?, promedio = ?, resultado = ?, detalle = ?
                WHERE id = ?
            """, (recuperacion, promedio, resultado, detalle, estudiante_id))
            conn.commit()

        flash("Nota de recuperación guardada correctamente.", "success")
    except Exception as error:
        flash(f"No se pudo guardar la recuperación: {error}", "error")

    return redirect(url_for("index"))


@app.route("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
else:
    # En Render, gunicorn importa app.py. Inicializamos la tabla al arrancar.
    try:
        init_db()
    except Exception:
        # La página mostrará el error de conexión si las variables aún no están configuradas.
        pass
