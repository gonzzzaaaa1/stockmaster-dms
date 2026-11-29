"""Modelo de datos (DER del SRS): Usuario, Estado, Vehículo."""
import re
from datetime import date, datetime, timezone

from flask_login import UserMixin
from sqlalchemy.exc import IntegrityError

from .extensions import bcrypt, db, login_manager

VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")  # 17 caracteres, sin I, O ni Q (ISO 3779)


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(128), nullable=False)
    creado = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def set_password(self, password: str) -> None:
        self.password_hash = bcrypt.generate_password_hash(password).decode("utf-8")

    def check_password(self, password: str) -> bool:
        return bcrypt.check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))


class Estado(db.Model):
    """Estado_Stock = [Disponible | En_Preparacion | Reservado | Vendido]"""
    __tablename__ = "estados"

    id = db.Column(db.Integer, primary_key=True)
    descripcion = db.Column(db.String(30), unique=True, nullable=False)

    VALORES = ["Disponible", "En_Preparacion", "Reservado", "Vendido"]

    @property
    def etiqueta(self) -> str:
        return self.descripcion.replace("_", " ")

    @classmethod
    def seed(cls) -> None:
        existentes = {e.descripcion for e in cls.query.all()}
        for d in cls.VALORES:
            if d not in existentes:
                db.session.add(cls(descripcion=d))
        try:
            db.session.commit()
        except IntegrityError:  # otro worker los creó en paralelo
            db.session.rollback()

    @classmethod
    def por_nombre(cls, nombre: str):
        return cls.query.filter_by(descripcion=nombre).first()


class Vehiculo(db.Model):
    """Registro_Vehiculo = @ID_Interno + VIN + Marca + Modelo + Año + (Observaciones)"""
    __tablename__ = "vehiculos"

    id = db.Column(db.Integer, primary_key=True)
    vin = db.Column(db.String(17), unique=True, nullable=False, index=True)
    marca = db.Column(db.String(40), nullable=False)
    modelo = db.Column(db.String(60), nullable=False)
    anio = db.Column(db.Integer, nullable=False)
    color = db.Column(db.String(30), nullable=False)
    kilometraje = db.Column(db.Integer, nullable=False, default=0)
    precio_compra = db.Column(db.Numeric(12, 2), nullable=False)
    observaciones = db.Column(db.Text)
    fecha_ingreso = db.Column(db.Date, nullable=False, default=date.today)
    estado_id = db.Column(db.Integer, db.ForeignKey("estados.id"), nullable=False)
    creado_por_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"))

    estado = db.relationship("Estado", lazy="joined")
    creado_por = db.relationship("Usuario")

    @property
    def dias_en_stock(self) -> int:
        return (date.today() - self.fecha_ingreso).days

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "vin": self.vin,
            "marca": self.marca,
            "modelo": self.modelo,
            "anio": self.anio,
            "color": self.color,
            "kilometraje": self.kilometraje,
            "precio_compra": float(self.precio_compra),
            "observaciones": self.observaciones or "",
            "fecha_ingreso": self.fecha_ingreso.isoformat(),
            "estado": self.estado.descripcion,
            "estado_id": self.estado_id,
        }
