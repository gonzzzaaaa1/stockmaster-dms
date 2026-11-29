# StockMaster DMS — Prototipo funcional (Segunda Entrega)

**Alumno:** Gonzalo Catalan · Análisis de Sistemas · Escuela Da Vinci
**Base:** SRS "StockMaster DMS — Sistema de Gestión de Inventario y Stock Vehicular" (Primera Entrega)

Versión mínima del sistema definido en el SRS, enfocada en el requisito principal **CU-01 Registrar Vehículo** y su trazabilidad desde la base de datos hasta la interfaz, más un tasador de precios con Machine Learning.

## Qué incluye

| Requisito de la consigna | Implementación |
|---|---|
| Flask | App Factory (`app/__init__.py`) + 4 Blueprints: `main`, `auth`, `vehiculos`, `ia` |
| CRUD completo | Entidad **Vehículo** con SQLAlchemy: `POST /vehiculos/` · `GET /vehiculos/` y `/vehiculos/<id>` · `PUT`/`PATCH /vehiculos/<id>` · `DELETE /vehiculos/<id>` |
| Jinja2 + formularios | Templates en `app/templates/`, formulario de alta y modales de edición/baja |
| IA (scikit-learn) | `LinearRegression` que estima el precio de venta (USD) por marca, año y km. Entrenado en `ml/train.py`, serializado con **joblib** y cargado una sola vez al iniciar la app |
| Predicción en tiempo real | `POST /ia/predecir` (JSON). Pantalla **Tasador IA** con sliders y sugerencia automática en el alta de vehículos |
| `.env` + python-dotenv | `config.py` carga `SECRET_KEY` y `DATABASE_URL` desde `.env` (excluido en `.gitignore`) |
| Login con Bcrypt | Flask-Login + Flask-Bcrypt; las contraseñas se guardan como hash `$2b$` |
| Seguridad extra | CSRF (Flask-WTF) en todos los formularios y requests `fetch`, logout por POST, protección contra open-redirect |
| Render + PostgreSQL | `render.yaml` (Blueprint), `gunicorn run:app`, `DATABASE_URL` de PostgreSQL |

## Trazabilidad con el SRS

| SRS | Prototipo |
|---|---|
| Acontecimiento 1 / CU-01 Registrar Vehículo | `vehiculos.crear` · valida VIN (17 caracteres, sin I/O/Q, único) · asigna ID interno · estado inicial **Disponible** |
| Acontecimiento 2 / CU-02 Actualizar | `vehiculos.actualizar` (PUT/PATCH) · cambio de precio y estado |
| Acontecimiento 3 · alerta por permanencia | Dashboard: unidades con más de `DIAS_ALERTA_STOCK` días |
| ALM-01 Vehículos · Entidad Vehículo | tabla `vehiculos` (`app/models.py`) |
| Entidad Estado · `Estado_Stock` | tabla `estados`: Disponible, En_Preparacion, Reservado, Vendido |
| Diseño: Dark Mode / Glassmorphism, modales con desenfoque | `app/static/css/glass.css` |

## Estructura

```
stockmaster/
├── app/
│   ├── __init__.py        # create_app()
│   ├── extensions.py      # db, bcrypt, login_manager, csrf
│   ├── models.py          # Usuario, Estado, Vehiculo
│   ├── commands.py        # flask seed
│   ├── auth/              # login, registro, logout
│   ├── vehiculos/         # CRUD + validaciones
│   ├── ia/                # predictor.py + rutas del tasador
│   ├── main/              # dashboard, /salud
│   ├── templates/
│   └── static/
├── ml/
│   ├── train.py               # entrena y serializa el modelo
│   ├── dataset_vehiculos.csv  # dataset sintético (3000 filas, reproducible)
│   └── modelo_precio.joblib   # modelo entrenado
├── tests/test_app.py
├── config.py · run.py · requirements.txt · render.yaml · .env.example · .gitignore
```

## Correr en local

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env               # en Windows: copy .env.example .env
# editá .env y poné una SECRET_KEY:  python -c "import secrets; print(secrets.token_hex(32))"

python ml/train.py                 # (opcional) reentrena el modelo
flask --app run seed               # (opcional) datos demo: demo@stockmaster.app / demo1234
flask --app run run --debug        # http://127.0.0.1:5000
```

Tests: `pip install pytest && python -m pytest -q`

## Deploy en Render

1. Subí el proyecto a un repo de GitHub (el `.env` **no** se sube).
2. En Render: **New → Blueprint** y elegí el repo. Render lee `render.yaml` y crea:
   - la base **PostgreSQL** `stockmaster-db`
   - el Web Service con `pip install -r requirements.txt` y `gunicorn run:app`
   - `SECRET_KEY` generada automáticamente y `DATABASE_URL` conectada a la base.
3. Cuando termine el deploy, entrá a la URL y creá tu usuario desde **Crear cuenta**.
4. (Opcional) Datos demo: en el servicio → **Shell** → `flask --app run seed`.

Las tablas se crean solas al iniciar. Cada push a `main` redeploya automáticamente.

## Modelo de IA

- **Algoritmo:** Regresión Lineal (`sklearn.linear_model.LinearRegression`) dentro de un `Pipeline` con `OneHotEncoder` (marca) y `StandardScaler` (año, km).
- **Variable objetivo:** precio de venta de mercado en USD.
- **Datos:** dataset sintético generado con semilla fija (precio base por marca, depreciación por antigüedad y por km, más ruido).
- **Métricas (20% test):** R² ≈ 0.92 · MAE ≈ USD 2.000.
- **Uso en la app:** tasador en tiempo real, columna "Estimado IA" con margen sobre el precio de compra en el inventario y sugerencia automática al registrar una unidad.
