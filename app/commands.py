"""Comandos CLI: `flask --app run seed` carga datos de demostración."""
import random
from datetime import date, timedelta
from decimal import Decimal

import click
from flask import current_app

from .extensions import db
from .models import Estado, Usuario, Vehiculo

MODELOS = {
    "Toyota": ["Corolla", "Hilux", "Etios", "Yaris"], "Volkswagen": ["Amarok", "Gol Trend", "Taos", "Polo"],
    "Ford": ["Ranger", "Focus", "Territory"], "Chevrolet": ["Cruze", "Onix", "S10"],
    "Fiat": ["Cronos", "Toro", "Argo"], "Renault": ["Sandero", "Duster", "Kangoo"],
    "Peugeot": ["208", "2008", "Partner"], "Honda": ["HR-V", "Civic"], "Nissan": ["Frontier", "Kicks"],
    "Jeep": ["Renegade", "Compass"],
}
COLORES = ["Blanco", "Gris Plata", "Negro", "Rojo", "Azul", "Gris Oscuro"]
VIN_CHARS = "ABCDEFGHJKLMNPRSTUVWXYZ0123456789"


def register(app):
    @app.cli.command("seed")
    @click.option("--n", default=18, help="Cantidad de vehículos de demo")
    def seed(n):
        """Crea un usuario demo y vehículos de ejemplo."""
        rnd = random.Random(7)
        user = Usuario.query.filter_by(email="demo@stockmaster.app").first()
        if not user:
            user = Usuario(nombre="Usuario Demo", email="demo@stockmaster.app")
            user.set_password("demo1234")
            db.session.add(user)
            db.session.commit()

        estados = {e.descripcion: e.id for e in Estado.query.all()}
        pesos = [("Disponible", 6), ("En_Preparacion", 2), ("Reservado", 2), ("Vendido", 2)]
        hoy = date.today()
        for _ in range(n):
            marca = rnd.choice(list(MODELOS))
            anio = rnd.randint(hoy.year - 10, hoy.year)
            km = max(0, (hoy.year - anio) * rnd.randint(8000, 20000))
            predictor = current_app.extensions["predictor"]
            mercado = predictor.predecir(marca, anio, km) if predictor.disponible else 20000
            precio = Decimal(round(max(mercado, 4000) * rnd.uniform(0.78, 0.97), -1))
            estado = rnd.choices([p[0] for p in pesos], weights=[p[1] for p in pesos])[0]
            db.session.add(Vehiculo(
                vin="".join(rnd.choice(VIN_CHARS) for _ in range(17)),
                marca=marca, modelo=rnd.choice(MODELOS[marca]), anio=anio, color=rnd.choice(COLORES),
                kilometraje=km, precio_compra=precio,
                fecha_ingreso=hoy - timedelta(days=rnd.randint(1, 160)),
                estado_id=estados[estado], creado_por_id=user.id,
            ))
        db.session.commit()
        click.echo(f"OK: {n} vehículos creados. Login demo -> demo@stockmaster.app / demo1234")
