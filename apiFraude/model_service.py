from pathlib import Path
from typing import Any

import joblib


BASE_DIR = Path(__file__).resolve().parent
MODELO_PATH = BASE_DIR / "modelo_fraude.joblib"


class ModelService:
    def __init__(self) -> None:
        self.modelo = None
        self.variables: list[str] = []
        self.variables_numericas: list[str] = []
        self.variables_categoricas: list[str] = []
        self.umbral_revision = 0.50
        self.umbral_bloqueo = 0.85
        self.cargado = False

    def cargar(self) -> None:
        if self.cargado:
            return
        if not MODELO_PATH.exists():
            raise FileNotFoundError("No existe modelo_fraude.joblib")

        artefacto: Any = joblib.load(MODELO_PATH)
        if not isinstance(artefacto, dict) or "modelo" not in artefacto:
            raise ValueError("El archivo no contiene el artefacto esperado")

        self.modelo = artefacto["modelo"]
        self.variables = list(artefacto["variables"])
        self.variables_numericas = list(artefacto["variables_numericas"])
        self.variables_categoricas = list(artefacto["variables_categoricas"])
        self.umbral_revision = float(
            artefacto.get("umbral_revision", self.umbral_revision)
        )
        self.umbral_bloqueo = float(
            artefacto.get("umbral_bloqueo", self.umbral_bloqueo)
        )
        self.cargado = True


model_service = ModelService()
