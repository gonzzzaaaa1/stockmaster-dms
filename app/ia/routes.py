"""Tasador IA: predicción en tiempo real del precio de mercado (Regresión Lineal)."""
from datetime import date

from flask import Blueprint, current_app, jsonify, render_template, request
from flask_login import login_required

bp = Blueprint("ia", __name__)


@bp.before_request
@login_required
def _proteger():
    pass


@bp.get("/tasador")
def tasador():
    p = current_app.extensions["predictor"]
    return render_template("ia/tasador.html", marcas=p.marcas, info=p.info, disponible=p.disponible,
                           anio_actual=date.today().year)


@bp.post("/predecir")
def predecir():
    p = current_app.extensions["predictor"]
    if not p.disponible:
        return jsonify({"ok": False, "error": "Modelo no disponible."}), 503

    data = request.get_json(silent=True) or request.form
    marca = (data.get("marca") or "").strip()
    try:
        anio = int(data.get("anio"))
        km = int(data.get("kilometraje"))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Año y kilometraje deben ser números."}), 400

    if marca not in p.marcas:
        return jsonify({"ok": False, "error": "Marca no soportada por el modelo."}), 400
    if not 1990 <= anio <= date.today().year + 1 or km < 0 or km > 1_000_000:
        return jsonify({"ok": False, "error": "Valores fuera de rango."}), 400

    valor = p.predecir(marca, anio, km)
    mae = p.metricas.get("mae_usd", 0)
    resultado = {
        "ok": True,
        "precio_estimado_usd": valor,
        "rango_usd": [max(valor - mae, 0), valor + mae],
        "entrada": {"marca": marca, "anio": anio, "kilometraje": km},
    }

    precio_compra = data.get("precio_compra")
    if precio_compra:
        try:
            pc = float(precio_compra)
            if pc > 0:
                resultado["margen_usd"] = round(valor - pc, 2)
                resultado["margen_pct"] = round((valor - pc) / pc * 100, 1)
        except ValueError:
            pass

    return jsonify(resultado)
