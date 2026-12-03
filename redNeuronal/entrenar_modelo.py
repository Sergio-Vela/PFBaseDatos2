# -*- coding: utf-8 -*-
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import classification_report, confusion_matrix, precision_recall_fscore_support
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight

BASE = Path(__file__).resolve().parent
CSV = BASE / "data" / "dataset_red_neuronal.csv"
SALIDA = BASE / "modelo_fraude.joblib"

FECHA = "fecha_hora_transaccion"
OBJETIVO = "is_fraud"

# Umbrales iniciales ilustrativos.
UMBRAL_REVISION = 0.50
UMBRAL_BLOQUEO = 0.85

NUMERICAS_BASE = [
    "amount_usd", "account_balance_usd", "is_new_merchant", "used_vpn",
    "ip_country_mismatch", "billing_shipping_mismatch", "cvv_retry_count",
    "merchant_risk_score", "prior_disputes", "hours_since_last_txn",
    "txn_count_last_24h", "distance_from_home_km", "velocity_score",
    "time_of_day_hour", "edad", "ingreso_mensual", "limite_credito",
    "antiguedad_cliente_dias", "antiguedad_tarjeta_dias",
    "dias_para_vencimiento", "gap_horas", "hist_conteo_previo",
    "hist_tiene_historial", "hist_gap_promedio", "hist_monto_promedio",
    "hist_monto_std", "hist_monto_max", "hist_operaciones_por_dia",
    "hist_ciudad_ya_vista", "hist_pais_ya_visto",
    "hist_categoria_ya_vista", "hist_hora_ya_vista",
    "hist_distancia_km", "hist_velocidad_kmh",
]

CATEGORICAS_BASE = [
    "merchant_category", "channel", "device_type", "moneda", "day_of_week",
    "card_type", "ciudad_residencia", "pais_residencia", "pos_ciudad",
    "pos_pais", "nombre_comercio", "categoria_comercio",
    "ciudad_comercio", "pais_comercio", "customer_city", "customer_country",
    "merchant_name", "merchant_city", "merchant_country", "pos_city",
    "pos_country",
]

PROHIBIDAS = {
    OBJETIVO, FECHA, "transaction_id", "customer_id", "card_id", "pos_id",
    "estado", "hist_fecha_anterior", "hist_primera_fecha_tarjeta",
}


def cargar_datos():
    if not CSV.exists():
        raise FileNotFoundError(f"No se encontro el CSV: {CSV}")

    df = pd.read_csv(CSV, encoding="utf-8-sig")
    requeridas = [FECHA, OBJETIVO]
    faltantes = [c for c in requeridas if c not in df.columns]
    if faltantes:
        raise ValueError(f"Faltan columnas obligatorias: {faltantes}")

    # El CSV contiene fechas con y sin milisegundos.
    df[FECHA] = pd.to_datetime(df[FECHA], format="mixed", errors="coerce")
    df[OBJETIVO] = pd.to_numeric(df[OBJETIVO], errors="coerce")
    df = df.dropna(subset=[FECHA, OBJETIVO]).copy()
    df = df[df[OBJETIVO].isin([0, 1])].copy()
    df[OBJETIVO] = df[OBJETIVO].astype(int)

    orden = [FECHA]
    if "transaction_id" in df.columns:
        orden.append("transaction_id")
    df = df.sort_values(orden, kind="stable").reset_index(drop=True)

    print(f"\nTransacciones utilizables: {len(df):,}")
    print(f"Legitimas: {(df[OBJETIVO] == 0).sum():,}")
    print(f"Fraudes: {(df[OBJETIVO] == 1).sum():,}")
    return df


def seleccionar_variables(df):
    numericas = [c for c in NUMERICAS_BASE if c in df.columns]

    # Incluir otras variables historicas numericas generadas por
    # historical_profiles.py, pero nunca fechas historicas crudas.
    for c in df.columns:
        if (c.startswith("hist_") and "fecha" not in c.lower()
                and c not in numericas
                and (pd.api.types.is_numeric_dtype(df[c])
                     or pd.api.types.is_bool_dtype(df[c]))):
            numericas.append(c)

    categoricas = [c for c in CATEGORICAS_BASE if c in df.columns]
    numericas = [c for c in dict.fromkeys(numericas) if c not in PROHIBIDAS]
    categoricas = [c for c in dict.fromkeys(categoricas) if c not in PROHIBIDAS]

    if not numericas and not categoricas:
        raise ValueError("No se encontraron variables predictoras reconocidas.")

    print("\nVariables numericas:")
    print(numericas)
    print("\nVariables categoricas:")
    print(categoricas)
    return numericas, categoricas


def mostrar_particion(nombre, df):
    legitimas = int((df[OBJETIVO] == 0).sum())
    fraudes = int((df[OBJETIVO] == 1).sum())
    print(f"\n{nombre}: {len(df):,} registros")
    print(f"Legitimas: {legitimas:,} | Fraudes: {fraudes:,}")
    print(f"Fraude: {fraudes / len(df) * 100:.3f}%")
    print(f"Periodo: {df[FECHA].min()} -> {df[FECHA].max()}")
    if legitimas == 0 or fraudes == 0:
        raise ValueError(f"{nombre} debe contener ambas clases.")


def evaluar(nombre, y_real, riesgos, umbral):
    pred = (riesgos >= umbral).astype(int)
    matriz = confusion_matrix(y_real, pred, labels=[0, 1])
    tn, fp, fn, tp = matriz.ravel()
    print(f"\n{nombre} | umbral={umbral:.2f}")
    print("Matriz [[TN, FP], [FN, TP]]:")
    print(matriz)
    print(f"Legitimas marcadas como fraude (FP): {fp:,}")
    print(f"Fraudes no detectados (FN): {fn:,}")
    print(classification_report(
        y_real, pred, labels=[0, 1],
        target_names=["Legitima", "Fraude"], zero_division=0
    ))


def main():
    df = cargar_datos()
    num_cols, cat_cols = seleccionar_variables(df)
    variables = num_cols + cat_cols

    # 64% entrenamiento + 16% validacion = 80% desarrollo.
    # El 20% final se reserva para la prueba definitiva.
    corte_train = int(len(df) * 0.64)
    corte_val = int(len(df) * 0.80)
    train = df.iloc[:corte_train].copy()
    val = df.iloc[corte_train:corte_val].copy()
    test = df.iloc[corte_val:].copy()

    mostrar_particion("ENTRENAMIENTO (64%)", train)
    mostrar_particion("VALIDACION (16%)", val)
    mostrar_particion("PRUEBA FINAL (20%)", test)

    X_train, y_train = train[variables].copy(), train[OBJETIVO]
    X_val, y_val = val[variables].copy(), val[OBJETIVO]
    X_test, y_test = test[variables].copy(), test[OBJETIVO]

    for col in num_cols:
        X_train[col] = pd.to_numeric(X_train[col], errors="coerce")
        X_val[col] = pd.to_numeric(X_val[col], errors="coerce")
        X_test[col] = pd.to_numeric(X_test[col], errors="coerce")

    transformadores = []
    if num_cols:
        proc_num = Pipeline([
            ("imputar", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("escalar", StandardScaler()),
        ])
        transformadores.append(("numericas", proc_num, num_cols))

    if cat_cols:
        proc_cat = Pipeline([
            ("imputar", SimpleImputer(strategy="constant", fill_value="SIN_DATO")),
            ("codificar", OneHotEncoder(handle_unknown="ignore")),
        ])
        transformadores.append(("categoricas", proc_cat, cat_cols))

    preprocesamiento = ColumnTransformer(transformadores)
    red = MLPClassifier(
        hidden_layer_sizes=(64, 32),
        activation="relu",
        solver="adam",
        alpha=0.001,
        batch_size=256,
        learning_rate_init=0.001,
        max_iter=200,
        early_stopping=False,
        random_state=42,
        verbose=True,
    )
    modelo = Pipeline([
        ("preprocesamiento", preprocesamiento),
        ("red", red),
    ])

    # Pondera la clase minoritaria sin duplicar ni alterar el conjunto.
    pesos = compute_sample_weight(class_weight="balanced", y=y_train)

    print("\nEntrenando la red neuronal...")
    modelo.fit(X_train, y_train, red__sample_weight=pesos)

    indice_fraude = list(modelo.classes_).index(1)
    riesgos_val = modelo.predict_proba(X_val)[:, indice_fraude]

    print("\n===== COMPARACION DE UMBRALES EN VALIDACION =====")
    print("Umbral | Precision fraude | Sensibilidad/Recall | F1 fraude")
    for umbral in (0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.85, 0.90):
        pred = (riesgos_val >= umbral).astype(int)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_val, pred, labels=[1], zero_division=0
        )
        print(f"{umbral:>6.2f} | {precision[0]:>17.3f} | "
              f"{recall[0]:>20.3f} | {f1[0]:.3f}")

    if UMBRAL_REVISION >= UMBRAL_BLOQUEO:
        raise ValueError("El umbral de revision debe ser menor al de bloqueo.")

    evaluar("VALIDACION: revision o bloqueo", y_val, riesgos_val, UMBRAL_REVISION)
    evaluar("VALIDACION: bloqueo", y_val, riesgos_val, UMBRAL_BLOQUEO)

    # Se usa prueba solo despues de entrenar y fijar los umbrales.
    riesgos_test = modelo.predict_proba(X_test)[:, indice_fraude]
    print("\n===== EVALUACION FINAL EN PRUEBA =====")
    evaluar("PRUEBA: revision o bloqueo", y_test, riesgos_test, UMBRAL_REVISION)
    evaluar("PRUEBA: bloqueo", y_test, riesgos_test, UMBRAL_BLOQUEO)

    artefacto = {
        "modelo": modelo,
        "variables": variables,
        "variables_numericas": num_cols,
        "variables_categoricas": cat_cols,
        "umbral_revision": UMBRAL_REVISION,
        "umbral_bloqueo": UMBRAL_BLOQUEO,
    }
    joblib.dump(artefacto, SALIDA)
    print(f"\nModelo y preprocesamiento guardados en: {SALIDA}")
    print("Los umbrales guardados son iniciales; revisa la validacion antes de fijarlos.")


if __name__ == "__main__":
    main()
