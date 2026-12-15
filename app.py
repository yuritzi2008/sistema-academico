import os
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "clave-local-sistema-academico")

# Los registros se mantienen mientras el servidor esté ejecutándose.
estudiantes = []


def evaluar_estudiante(nombre, nota_medio, nota_fin, asistencia, nota_recuperacion=None):
    """Aplica las mismas condiciones del algoritmo académico ESPOCH."""
    if asistencia < 75:
        return "Reprueba por faltas", "reprobado", None

    promedio_ciclo = (nota_medio + nota_fin) / 2

    if promedio_ciclo < 4:
        return "Reprueba por notas", "reprobado", promedio_ciclo

    if promedio_ciclo >= 7:
        return "Aprueba con las notas de medio ciclo y fin de ciclo", "aprobado", promedio_ciclo

    if nota_recuperacion is None:
        return "Debe dar la prueba de recuperación", "pendiente", promedio_ciclo

    promedio_recuperacion = (promedio_ciclo + nota_recuperacion) / 2

    if promedio_recuperacion >= 7:
        return "Aprueba con el examen de recuperación", "aprobado", promedio_ciclo

    return "Reprueba por notas con examen de recuperación", "reprobado", promedio_ciclo


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        accion = request.form.get("accion", "agregar")

        if accion == "limpiar":
            estudiantes.clear()
            flash("Se limpiaron los registros.", "info")
            return redirect(url_for("index"))

        nombre = request.form.get("nombre", "").strip()
        try:
            nota_medio = float(request.form.get("nota_medio", ""))
            nota_fin = float(request.form.get("nota_fin", ""))
            asistencia = float(request.form.get("asistencia", ""))
            recuperacion_texto = request.form.get("nota_recuperacion", "").strip()
            nota_recuperacion = float(recuperacion_texto) if recuperacion_texto else None
        except ValueError:
            flash("Ingresa valores numéricos válidos en las notas y la asistencia.", "error")
            return redirect(url_for("index"))

        if not nombre:
            flash("Escribe el nombre y apellido del estudiante.", "error")
            return redirect(url_for("index"))

        if not (0 <= nota_medio <= 10 and 0 <= nota_fin <= 10):
            flash("Las notas de medio ciclo y fin de ciclo deben estar entre 0 y 10.", "error")
            return redirect(url_for("index"))

        if not 0 <= asistencia <= 100:
            flash("La asistencia debe estar entre 0 y 100.", "error")
            return redirect(url_for("index"))

        if nota_recuperacion is not None and not 0 <= nota_recuperacion <= 10:
            flash("La nota de recuperación debe estar entre 0 y 10.", "error")
            return redirect(url_for("index"))

        # Primero se evalúa sin recuperación para saber si realmente la necesita.
        resultado_inicial, estado_inicial, promedio = evaluar_estudiante(
            nombre, nota_medio, nota_fin, asistencia
        )

        if estado_inicial == "pendiente" and nota_recuperacion is None:
            flash("Este estudiante necesita recuperación. Ingresa su nota de recuperación.", "error")
            return redirect(url_for("index"))

        if estado_inicial != "pendiente" and nota_recuperacion is not None:
            # Se ignora una nota de recuperación si no corresponde.
            nota_recuperacion = None

        resultado, estado, promedio = evaluar_estudiante(
            nombre, nota_medio, nota_fin, asistencia, nota_recuperacion
        )

        estudiantes.append({
            "nombre": nombre,
            "nota_medio": nota_medio,
            "nota_fin": nota_fin,
            "asistencia": asistencia,
            "promedio": promedio,
            "nota_recuperacion": nota_recuperacion,
            "resultado": resultado,
            "estado": estado
        })
        flash(f"Se agregó el resultado de {nombre}.", "success")
        return redirect(url_for("index"))

    total = len(estudiantes)
    aprobados = sum(1 for e in estudiantes if e["estado"] == "aprobado")
    reprobados = sum(1 for e in estudiantes if e["estado"] == "reprobado")
    return render_template(
        "index.html",
        estudiantes=estudiantes,
        total=total,
        aprobados=aprobados,
        reprobados=reprobados
    )


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=puerto, debug=True)
