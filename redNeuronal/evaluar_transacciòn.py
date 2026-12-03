# -*- coding: utf-8 -*-
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
RUTA_MODELO = BASE / "modelo_fraude.joblib"

if not RUTA_MODELO.exists():
    raise FileNotFoundError(
        f"No existe {RUTA_MODELO}. Ejecuta primero entrenar_modelo.py."
    )

artefacto = joblib.load(RUTA_MODELO)
modelo = artefacto["modelo"]
variables = artefacto["variables"]
indice_fraude = list(modelo.classes_).index(1)


def evaluar_transaccion(transaccion):
    """
    Recibe un diccionario cuyas claves son los nombres de las variables
    del CSV. Para una evaluacion real deben enviarse tambien los datos
    historicos calculados antes de la transaccion actual.
    """
    if not isinstance(transaccion, dict):
        raise TypeError("transaccion debe ser un diccionario.")

    # Conserva el mismo orden y las mismas columnas del entrenamiento.
    fila = {
        variable: transaccion.get(variable, np.nan)
        for variable in variables
    }
    entrada = pd.DataFrame([fila], columns=variables)

    riesgo = float(modelo.predict_proba(entrada)[0, indice_fraude])

    if riesgo >= artefacto["umbral_bloqueo"]:
        decision = "RECHAZAR_Y_BLOQUEAR"
    elif riesgo >= artefacto["umbral_revision"]:
        decision = "ENVIAR_A_REVISION"
    else:
        decision = "APROBAR"

    return {"riesgo": riesgo, "decision": decision}


if __name__ == "__main__":
    print("Modelo cargado correctamente.")
    print(f"Variables esperadas ({len(variables)}):")
    for variable in variables:
        print(f" - {variable}")

    # Datos de ejemplo para verificar que el modelo carga y predice.
    # No representa una compra real: completa todas las variables con
    # los datos de la transaccion y su historial al integrar la aplicacion.
    ejemplo = {
        "amount_usd": 50.00,
        "time_of_day_hour": 16,
        "txn_count_last_24h": 50,
        "distance_from_home_km": 500000.0,
        "merchant_category": "ELECTRONICS",
        "channel": "ONLINE",
        "device_type": "MOBILE",
    }
    resultado = evaluar_transaccion(ejemplo)
    print(f"\nPuntaje de riesgo: {resultado['riesgo']:.4f}")
    print(f"Decision: {resultado['decision']}")
    print("Nota: el ejemplo omite variables; el preprocesador las imputara.")
