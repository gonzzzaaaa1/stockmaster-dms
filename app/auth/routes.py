from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..models import Usuario

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = Usuario.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user, remember=bool(request.form.get("recordar")))
            destino = request.args.get("next", "")
            # Evita open-redirect: solo rutas internas
            if not destino.startswith("/") or urlsplit(destino).netloc:
                destino = url_for("main.dashboard")
            return redirect(destino)
        flash("Email o contraseña incorrectos.", "error")

    return render_template("auth/login.html")


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    datos = {"nombre": "", "email": ""}
    if request.method == "POST":
        datos["nombre"] = request.form.get("nombre", "").strip()
        datos["email"] = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirmar = request.form.get("confirmar", "")

        errores = []
        if len(datos["nombre"]) < 2:
            errores.append("Ingresá tu nombre.")
        if "@" not in datos["email"] or "." not in datos["email"].split("@")[-1]:
            errores.append("Ingresá un email válido.")
        if len(password) < 8:
            errores.append("La contraseña debe tener al menos 8 caracteres.")
        if password != confirmar:
            errores.append("Las contraseñas no coinciden.")
        if Usuario.query.filter_by(email=datos["email"]).first():
            errores.append("Ya existe una cuenta con ese email.")

        if errores:
            for e in errores:
                flash(e, "error")
        else:
            user = Usuario(nombre=datos["nombre"], email=datos["email"])
            user.set_password(password)  # hash Bcrypt, nunca texto plano
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash(f"Bienvenido, {user.nombre}.", "success")
            return redirect(url_for("main.dashboard"))

    return render_template("auth/registro.html", datos=datos)


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("auth.login"))
