"""Envoltorio del modelo serializado con joblib."""
from pathlib import Path

import joblib
import pandas as pd


class Predictor:
    def __init__(self, artefacto: dict | None):
        self.artefacto = artefacto

    @classmethod
    def load(cls, path: str) -> "Predictor":
        p = Path(path)
        if not p.exists():
            return cls(None)
        return cls(joblib.load(p))

    @property
    def disponible(self) -> bool:
        return self.artefacto is not None

    @property
    def marcas(self) -> list[str]:
        return self.artefacto["marcas"] if self.artefacto else []

    @property
    def metricas(self) -> dict:
        return self.artefacto["metricas"] if self.artefacto else {}

    @property
    def info(self) -> dict:
        if not self.artefacto:
            return {}
        return {k: self.artefacto[k] for k in ("algoritmo", "entrenado", "metricas", "features")}

    def predecir(self, marca: str, anio: int, kilometraje: int) -> float:
        if not self.artefacto:
            raise RuntimeError("Modelo no disponible. Ejecutá: python ml/train.py")
        X = pd.DataFrame([{"marca": marca, "anio": int(anio), "kilometraje": int(kilometraje)}])
        valor = float(self.artefacto["pipeline"].predict(X)[0])
        return max(round(valor, -1), 0.0)
