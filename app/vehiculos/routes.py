"""CRUD de Vehículos (CU-01 Registrar, CU-02 Actualizar, baja).

Create  -> POST   /vehiculos/
Read    -> GET    /vehiculos/          (listado)   GET /vehiculos/<id>  (detalle JSON)
Update  -> PUT    /vehiculos/<id>
Delete  -> DELETE /vehiculos/<id>
"""
from flask import Blueprint, current_app, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..extensions import db
from ..models import Estado, Vehiculo
from .validators import validar_vehiculo

bp = Blueprint("vehiculos", __name__)


@bp.before_request
@login_required
def _proteger():
    """Todas las rutas del CRUD requieren sesión."""


def _valor_estimado(v: Vehiculo):
    predictor = current_app.extensions["predictor"]
    if not predictor.disponible:
        return None
    return predictor.predecir(v.marca, v.anio, v.kilometraje)


# ---------- READ ----------
@bp.get("/")
def listar():
    q = request.args.get("q", "").strip()
    estado_id = request.args.get("estado", type=int)

    consulta = Vehiculo.query.order_by(Vehiculo.fecha_ingreso.desc(), Vehiculo.id.desc())
    if q:
        like = f"%{q}%"
        consulta = consulta.filter(or_(Vehiculo.vin.ilike(like), Vehiculo.marca.ilike(like),
                                       Vehiculo.modelo.ilike(like), Vehiculo.color.ilike(like)))
    if estado_id:
        consulta = consulta.filter_by(estado_id=estado_id)

    vehiculos = consulta.all()
    estimados = {v.id: _valor_estimado(v) for v in vehiculos}
    return render_template("vehiculos/lista.html", vehiculos=vehiculos, estimados=estimados,
                           estados=Estado.query.order_by(Estado.id).all(), q=q, estado_id=estado_id,
                           dias_alerta=current_app.config["DIAS_ALERTA_STOCK"])


@bp.get("/<int:vehiculo_id>")
def detalle(vehiculo_id):
    v = db.get_or_404(Vehiculo, vehiculo_id)
    data = v.to_dict()
    data["valor_estimado_usd"] = _valor_estimado(v)
    return jsonify(data)


# ---------- CREATE ----------
@bp.get("/nuevo")
def nuevo():
    return render_template("vehiculos/form.html", datos={}, estados=Estado.query.order_by(Estado.id).all(),
                           marcas=current_app.extensions["predictor"].marcas)


@bp.post("/")
def crear():
    limpio, errores = validar_vehiculo(request.form)
    if errores:
        for e in errores:
            flash(e, "error")
        return render_template("vehiculos/form.html", datos=request.form,
                               estados=Estado.query.order_by(Estado.id).all(),
                               marcas=current_app.extensions["predictor"].marcas), 422

    # Postcondición CU-01: el vehículo queda "Disponible" salvo que se indique otro estado
    limpio.setdefault("estado_id", Estado.por_nombre("Disponible").id)
    v = Vehiculo(**limpio, creado_por_id=current_user.id)
    db.session.add(v)
    db.session.commit()
    flash(f"Vehículo registrado con ID interno #{v.id:05d}.", "success")
    return redirect(url_for("vehiculos.listar"))


# ---------- UPDATE ----------
@bp.route("/<int:vehiculo_id>", methods=["PUT", "PATCH"])
def actualizar(vehiculo_id):
    v = db.get_or_404(Vehiculo, vehiculo_id)
    data = request.get_json(silent=True) or request.form

    if request.method == "PATCH":  # actualización parcial: completa con los valores actuales
        base = {k: str(val) for k, val in v.to_dict().items()}
        base.update({k: str(val) for k, val in data.items()})
        data = base

    limpio, errores = validar_vehiculo(data, vehiculo_id=v.id)
    if errores:
        return jsonify({"ok": False, "errores": errores}), 422

    for campo, valor in limpio.items():
        setattr(v, campo, valor)
    db.session.commit()
    return jsonify({"ok": True, "vehiculo": v.to_dict(), "mensaje": "Vehículo actualizado."})


# ---------- DELETE ----------
@bp.delete("/<int:vehiculo_id>")
def eliminar(vehiculo_id):
    v = db.get_or_404(Vehiculo, vehiculo_id)
    db.session.delete(v)
    db.session.commit()
    return jsonify({"ok": True, "mensaje": f"Vehículo {v.vin} eliminado."})
