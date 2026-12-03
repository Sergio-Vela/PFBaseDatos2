import pandas as pd

from pathlib import Path

CARPETA_PROYECTO = Path(__file__).resolve().parent
archivo = CARPETA_PROYECTO / "data" / "dataset_red_neuronal.csv"
df = pd.read_csv(archivo, encoding="utf-8-sig")

# Ordenar cronológicamente
df["fecha_hora_transaccion"] = pd.to_datetime(
    df["fecha_hora_transaccion"],
    format="mixed",
    errors="coerce"
)

df = df.dropna(subset=["fecha_hora_transaccion"])

df = df.sort_values("fecha_hora_transaccion").reset_index(drop=True)

# División 80/20
punto_corte = int(len(df) * 0.80)

entrenamiento = df.iloc[:punto_corte]
evaluacion = df.iloc[punto_corte:]

for nombre, datos in [
    ("ENTRENAMIENTO (80 %)", entrenamiento),
    ("EVALUACIÓN (20 %)", evaluacion)
]:
    fraudes = int(datos["is_fraud"].sum())
    legitimas = len(datos) - fraudes

    print(f"\n{nombre}")
    print(f"Total: {len(datos):,}")
    print(f"Legítimas: {legitimas:,}")
    print(f"Fraudes: {fraudes:,}")
    print(f"Porcentaje de fraude: {fraudes / len(datos) * 100:.3f} %")
    print(f"Desde: {datos['fecha_hora_transaccion'].min()}")
    print(f"Hasta: {datos['fecha_hora_transaccion'].max()}")