import pytest

from app import create_app
from app.extensions import db
from app.models import Estado, Usuario, Vehiculo
from config import TestConfig

VIN = "8AJBA3FS5N0123456"
DATOS = {"vin": VIN, "marca": "Toyota", "modelo": "Hilux", "anio": "2021", "color": "Blanco",
         "kilometraje": "45000", "precio_compra": "28000"}


@pytest.fixture
def client():
    app = create_app(TestConfig)
    with app.app_context():
        c = app.test_client()
        c.post("/auth/registro", data={"nombre": "Gonza", "email": "g@test.com",
                                       "password": "secreto123", "confirmar": "secreto123"})
        yield c
        db.drop_all()


def test_password_hasheada_con_bcrypt(client):
    u = Usuario.query.filter_by(email="g@test.com").first()
    assert u.password_hash.startswith("$2b$") and "secreto123" not in u.password_hash
    assert u.check_password("secreto123")


def test_rutas_protegidas():
    app = create_app(TestConfig)
    r = app.test_client().get("/vehiculos/")
    assert r.status_code == 302 and "/auth/login" in r.headers["Location"]


def test_crud_completo(client):
    # CREATE
    r = client.post("/vehiculos/", data=DATOS)
    assert r.status_code == 302
    v = Vehiculo.query.filter_by(vin=VIN).one()
    assert v.estado.descripcion == "Disponible"
    # VIN duplicado
    assert client.post("/vehiculos/", data=DATOS).status_code == 422
    # READ
    assert b"Hilux" in client.get("/vehiculos/").data
    assert client.get(f"/vehiculos/{v.id}").json["vin"] == VIN
    # UPDATE (PUT)
    reservado = Estado.por_nombre("Reservado").id
    r = client.put(f"/vehiculos/{v.id}", json={**DATOS, "modelo": "Hilux SRX", "estado_id": reservado})
    assert r.status_code == 200 and r.json["vehiculo"]["estado"] == "Reservado"
    # UPDATE (PATCH parcial)
    r = client.patch(f"/vehiculos/{v.id}", json={"precio_compra": "30000"})
    assert r.status_code == 200 and r.json["vehiculo"]["precio_compra"] == 30000
    # VIN inválido
    assert client.put(f"/vehiculos/{v.id}", json={**DATOS, "vin": "IOQ"}).status_code == 422
    # DELETE
    assert client.delete(f"/vehiculos/{v.id}").status_code == 200
    assert Vehiculo.query.count() == 0


def test_prediccion_ia(client):
    r = client.post("/ia/predecir", json={"marca": "Toyota", "anio": 2022, "kilometraje": 40000,
                                          "precio_compra": 20000})
    assert r.status_code == 200
    nuevo = r.json["precio_estimado_usd"]
    viejo = client.post("/ia/predecir", json={"marca": "Toyota", "anio": 2014, "kilometraje": 160000}).json
    assert nuevo > viejo["precio_estimado_usd"] > 0
    assert "margen_pct" in r.json
    assert client.post("/ia/predecir", json={"marca": "X", "anio": 2020, "kilometraje": 1}).status_code == 400


def test_paginas_renderizan(client):
    for url in ("/dashboard", "/vehiculos/", "/vehiculos/nuevo", "/ia/tasador"):
        assert client.get(url).status_code == 200, url
