"""StockMaster DMS — App Factory."""
from pathlib import Path

from flask import Flask

from config import Config
from .extensions import bcrypt, csrf, db, login_manager


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        raise RuntimeError("Falta SECRET_KEY. Definila en el archivo .env (ver .env.example).")

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    from .auth.routes import bp as auth_bp
    from .ia.routes import bp as ia_bp
    from .main.routes import bp as main_bp
    from .vehiculos.routes import bp as vehiculos_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(vehiculos_bp, url_prefix="/vehiculos")
    app.register_blueprint(ia_bp, url_prefix="/ia")

    # Modelo de ML: se carga una sola vez al iniciar la aplicación
    from .ia.predictor import Predictor
    app.extensions["predictor"] = Predictor.load(app.config["MODEL_PATH"])

    from . import commands
    commands.register(app)

    with app.app_context():
        from .models import Estado
        db.create_all()
        Estado.seed()

    return app
