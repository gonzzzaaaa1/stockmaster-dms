from datetime import date, timedelta

from flask import Blueprint, current_app, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Estado, Vehiculo

bp = Blueprint("main", __name__)


@bp.get("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("auth.login"))


@bp.get("/dashboard")
@login_required
def dashboard():
    conteo = dict(
        db.session.query(Estado.descripcion, func.count(Vehiculo.id))
        .outerjoin(Vehiculo, Vehiculo.estado_id == Estado.id)
        .group_by(Estado.descripcion).all()
    )
    total = sum(conteo.values())

    en_stock = Vehiculo.query.join(Estado).filter(Estado.descripcion != "Vendido")
    valor_stock = en_stock.with_entities(func.coalesce(func.sum(Vehiculo.precio_compra), 0)).scalar()

    dias = current_app.config["DIAS_ALERTA_STOCK"]
    limite = date.today() - timedelta(days=dias)
    alertas = (en_stock.filter(Vehiculo.fecha_ingreso <= limite)
               .order_by(Vehiculo.fecha_ingreso).limit(6).all())
    recientes = Vehiculo.query.order_by(Vehiculo.id.desc()).limit(5).all()

    return render_template("main/dashboard.html", conteo=conteo, total=total, valor_stock=float(valor_stock),
                           alertas=alertas, recientes=recientes, dias_alerta=dias,
                           estados=Estado.VALORES)


@bp.get("/salud")
def salud():
    return {"status": "ok"}
