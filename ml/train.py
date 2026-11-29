"""Entrena el modelo de Regresión Lineal que estima el precio de venta de mercado
(USD) de un vehículo usado a partir de su marca, año y kilometraje.

Uso:
    python ml/train.py

Genera ml/dataset_vehiculos.csv (dataset sintético reproducible) y
ml/modelo_precio.joblib (pipeline serializado + métricas).
"""
from datetime import date, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

OUT_DIR = Path(__file__).resolve().parent
SEED = 42

# Precio base de referencia (USD) por marca para una unidad 0 km del año actual
MARCAS = {
    "Toyota": 31000, "Volkswagen": 27500, "Ford": 28000, "Chevrolet": 25500,
    "Fiat": 19500, "Renault": 21000, "Peugeot": 23500, "Honda": 29500,
    "Nissan": 26000, "Jeep": 33000,
}
FEATURES = ["marca", "anio", "kilometraje"]
TARGET = "precio_venta_usd"


def generar_dataset(n: int = 3000) -> pd.DataFrame:
    rng = np.random.default_rng(SEED)
    hoy = date.today().year
    marcas = rng.choice(list(MARCAS), size=n)
    anios = rng.integers(hoy - 15, hoy + 1, size=n)
    edad = hoy - anios
    km = np.clip(edad * rng.normal(14000, 4500, size=n) + rng.normal(0, 3000, size=n), 0, None).round(-2)

    base = np.array([MARCAS[m] for m in marcas])
    precio = base - 1350 * edad - 0.055 * km + rng.normal(0, 1300, size=n)
    precio = np.clip(precio, 2500, None).round(-1)

    return pd.DataFrame({"marca": marcas, "anio": anios, "kilometraje": km.astype(int), TARGET: precio})


def entrenar(df: pd.DataFrame) -> dict:
    X, y = df[FEATURES], df[TARGET]
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=SEED)

    pipe = Pipeline([
        ("prep", ColumnTransformer([
            ("marca", OneHotEncoder(handle_unknown="ignore"), ["marca"]),
            ("num", StandardScaler(), ["anio", "kilometraje"]),
        ])),
        ("reg", LinearRegression()),
    ])
    pipe.fit(X_tr, y_tr)
    pred = pipe.predict(X_te)

    return {
        "pipeline": pipe,
        "features": FEATURES,
        "marcas": sorted(MARCAS),
        "metricas": {
            "r2": round(float(r2_score(y_te, pred)), 4),
            "mae_usd": round(float(mean_absolute_error(y_te, pred)), 2),
            "n_train": int(len(X_tr)),
            "n_test": int(len(X_te)),
        },
        "algoritmo": "LinearRegression (scikit-learn)",
        "entrenado": datetime.now().isoformat(timespec="seconds"),
    }


if __name__ == "__main__":
    df = generar_dataset()
    df.to_csv(OUT_DIR / "dataset_vehiculos.csv", index=False)
    artefacto = entrenar(df)
    joblib.dump(artefacto, OUT_DIR / "modelo_precio.joblib")
    m = artefacto["metricas"]
    print(f"Modelo guardado en {OUT_DIR / 'modelo_precio.joblib'}")
    print(f"R² = {m['r2']}  |  MAE = USD {m['mae_usd']:,.0f}  |  train={m['n_train']} test={m['n_test']}")
