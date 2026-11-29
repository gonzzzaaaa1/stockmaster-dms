from datetime import date
from decimal import Decimal, InvalidOperation

from ..extensions import db
from ..models import VIN_RE, Estado, Vehiculo


def validar_vehiculo(data, vehiculo_id: int | None = None) -> tuple[dict, list[str]]:
    """Valida los datos del formulario (CU-01). Devuelve (limpios, errores)."""
    errores: list[str] = []
    g = lambda k: str(data.get(k) if data.get(k) is not None else "").strip()

    limpio = {
        "vin": g("vin").upper(),
        "marca": g("marca"),
        "modelo": g("modelo"),
        "color": g("color"),
        "observaciones": g("observaciones") or None,
    }

    if not VIN_RE.match(limpio["vin"]):
        errores.append("VIN inválido: deben ser 17 caracteres alfanuméricos (sin I, O ni Q).")
    else:
        existente = Vehiculo.query.filter_by(vin=limpio["vin"]).first()
        if existente and existente.id != vehiculo_id:
            errores.append("Ya existe un vehículo registrado con ese VIN.")

    for campo, nombre in (("marca", "Marca"), ("modelo", "Modelo"), ("color", "Color")):
        if not limpio[campo]:
            errores.append(f"{nombre} es obligatorio.")

    try:
        anio = int(g("anio"))
        if not 1950 <= anio <= date.today().year + 1:
            raise ValueError
        limpio["anio"] = anio
    except ValueError:
        errores.append("Año inválido.")

    try:
        km = int(g("kilometraje") or 0)
        if km < 0:
            raise ValueError
        limpio["kilometraje"] = km
    except ValueError:
        errores.append("Kilometraje inválido.")

    try:
        precio = Decimal(g("precio_compra").replace(",", "."))
        if precio <= 0:
            raise InvalidOperation
        limpio["precio_compra"] = precio
    except (InvalidOperation, ValueError):
        errores.append("Precio de compra inválido.")

    estado_raw = g("estado_id")
    if estado_raw:
        try:
            estado = db.session.get(Estado, int(estado_raw))
        except ValueError:
            estado = None
        if not estado:
            errores.append("Estado inválido.")
        else:
            limpio["estado_id"] = estado.id

    return limpio, errores
