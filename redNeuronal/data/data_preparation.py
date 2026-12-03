# -*- coding: utf-8 -*-
import logging
from pathlib import Path

import numpy as np
import pandas as pd

import db
import historical_profiles

logger = logging.getLogger(__name__)

# Carpeta donde se guardara el CSV generado.
CARPETA_DATA = Path(__file__).resolve().parent
ARCHIVO_CSV = CARPETA_DATA / "dataset_red_neuronal.csv"


# ==========================================================
# CONSULTA SQL
# ==========================================================
# FactTransaccion es la tabla principal.
# Se relaciona con:
#   DimCliente mediante customer_id.
#   DimTarjeta mediante card_id.
#   DimPOS mediante pos_id.
#   DimComercio mediante comercio_id de DimPOS.
#
# Se conservan los identificadores para rastrear las filas,
# pero no se utilizaran como entradas de la red neuronal.

QUERY_TRANSACCIONES = """
SELECT
    -- Identificadores de referencia
    t.transaction_id,
    t.customer_id,
    t.card_id,
    t.pos_id,

    -- Datos de la transaccion
    t.merchant_category,
    t.channel,
    t.device_type,
    t.account_balance_usd,
    t.is_new_merchant,
    t.used_vpn,
    t.ip_country_mismatch,
    t.billing_shipping_mismatch,
    t.cvv_retry_count,
    t.merchant_risk_score,
    t.prior_disputes,
    t.moneda,
    t.amount_usd,
    t.hours_since_last_txn,
    t.txn_count_last_24h,
    t.distance_from_home_km,
    t.velocity_score,
    t.time_of_day_hour,
    t.day_of_week,
    t.fecha_hora_transaccion,
    t.estado,

    -- Variable objetivo
    t.is_fraud,

    -- Informacion del cliente
    c.edad AS cliente_edad,
    c.ciudad_residencia AS cliente_ciudad,
    c.pais_residencia AS cliente_pais,
    c.ingreso_mensual AS cliente_ingreso_mensual,
    c.fecha_alta AS cliente_fecha_alta,

    -- Informacion de la tarjeta
    ta.card_type AS tarjeta_tipo,
    ta.limite_credito AS tarjeta_limite_credito,
    ta.fecha_emision AS tarjeta_fecha_emision,
    ta.fecha_vencimiento AS tarjeta_fecha_vencimiento,

    -- Informacion del POS
    p.ciudad AS pos_ciudad,
    p.pais AS pos_pais,
    p.latitud AS pos_latitud,
    p.longitud AS pos_longitud,

    -- Informacion del comercio
    co.nombre_comercio,
    co.categoria AS comercio_categoria,
    co.ciudad AS comercio_ciudad,
    co.pais AS comercio_pais,
    co.nivel_riesgo AS comercio_nivel_riesgo

FROM dbo.FactTransaccion AS t

INNER JOIN dbo.DimPOS AS p
    ON t.pos_id = p.pos_id

LEFT JOIN dbo.DimCliente AS c
    ON t.customer_id = c.customer_id

LEFT JOIN dbo.DimTarjeta AS ta
    ON t.card_id = ta.card_id

LEFT JOIN dbo.DimComercio AS co
    ON p.comercio_id = co.comercio_id

ORDER BY
    t.fecha_hora_transaccion,
    t.card_id,
    t.transaction_id
"""


# ==========================================================
# TIPOS DE DATOS
# ==========================================================

COLUMNAS_BOOLEANAS = [
    "is_new_merchant",
    "used_vpn",
    "ip_country_mismatch",
    "billing_shipping_mismatch",
]

COLUMNAS_NUMERICAS = [
    "account_balance_usd",
    "cvv_retry_count",
    "merchant_risk_score",
    "prior_disputes",
    "amount_usd",
    "hours_since_last_txn",
    "txn_count_last_24h",
    "distance_from_home_km",
    "velocity_score",
    "time_of_day_hour",
    "pos_latitud",
    "pos_longitud",
    "cliente_edad",
    "cliente_ingreso_mensual",
    "tarjeta_limite_credito",
    "comercio_nivel_riesgo",
]

COLUMNAS_FECHAS = [
    "fecha_hora_transaccion",
    "cliente_fecha_alta",
    "tarjeta_fecha_emision",
    "tarjeta_fecha_vencimiento",
]

COLUMNAS_TEXTO = [
    "merchant_category",
    "channel",
    "device_type",
    "moneda",
    "day_of_week",
    "cliente_ciudad",
    "cliente_pais",
    "tarjeta_tipo",
    "pos_ciudad",
    "pos_pais",
    "nombre_comercio",
    "comercio_categoria",
    "comercio_ciudad",
    "comercio_pais",
]


# ==========================================================
# CARGA DESDE SQL SERVER
# ==========================================================

def cargar_transacciones(limite_filas=None):
    """
    Consulta las transacciones y sus dimensiones en SQL Server.

    limite_filas:
        None = carga todas las transacciones.
        Entero = carga una muestra para pruebas.
    """

    query = QUERY_TRANSACCIONES

    if limite_filas is not None:
        limite_filas = int(limite_filas)

        if limite_filas <= 0:
            raise ValueError("limite_filas debe ser mayor que cero.")

        query = query.replace(
            "SELECT\n",
            f"SELECT TOP ({limite_filas})\n",
            1,
        )

    logger.info("Consultando datos de Fraude_Mart...")

    df = db.read_sql(query)

    logger.info("Transacciones obtenidas: %d", len(df))

    return df


# ==========================================================
# LIMPIEZA Y PREPARACION
# ==========================================================

def limpiar_y_preparar(df):
    """
    Limpia los tipos de datos y calcula caracteristicas
    relacionadas con la antiguedad del cliente y la tarjeta.

    No imputa valores faltantes. Esa tarea se realizara
    posteriormente dentro del pipeline de entrenamiento.
    """

    df = df.copy()

    # ------------------------------------------------------
    # 1. Fechas
    # ------------------------------------------------------

    for columna in COLUMNAS_FECHAS:
        df[columna] = pd.to_datetime(
            df[columna],
            errors="coerce",
        )

    filas_sin_fecha = df["fecha_hora_transaccion"].isna().sum()

    if filas_sin_fecha:
        logger.warning(
            "%d transacciones sin fecha valida seran descartadas.",
            filas_sin_fecha,
        )

        df = df.dropna(
            subset=["fecha_hora_transaccion"]
        ).copy()

    # ------------------------------------------------------
    # 2. Columnas numericas
    # ------------------------------------------------------

    for columna in COLUMNAS_NUMERICAS:
        df[columna] = pd.to_numeric(
            df[columna],
            errors="coerce",
        )

    # ------------------------------------------------------
    # 3. Columnas booleanas
    # ------------------------------------------------------
    # Se conservan como 0 y 1.
    # Los valores faltantes permanecen como NaN.

    for columna in COLUMNAS_BOOLEANAS:
        if columna in df.columns:
            df[columna] = pd.to_numeric(
                df[columna],
                errors='coerce'
            ).astype('float64')

            valores_invalidos = ~df[columna].isin([0, 1])
            df.loc[valores_invalidos, columna] = np.nan

    # ------------------------------------------------------
    # 4. Variable objetivo
    # ------------------------------------------------------

    df["is_fraud"] = pd.to_numeric(
        df["is_fraud"],
        errors="coerce",
    )

    filas_sin_etiqueta = df["is_fraud"].isna().sum()

    if filas_sin_etiqueta:
        logger.warning(
            "%d transacciones sin etiqueta seran descartadas.",
            filas_sin_etiqueta,
        )

        df = df.dropna(subset=["is_fraud"]).copy()

    df = df[df["is_fraud"].isin([0, 1])].copy()
    df["is_fraud"] = df["is_fraud"].astype(int)

    # ------------------------------------------------------
    # 5. Columnas de texto
    # ------------------------------------------------------
    # No convertimos los nulos en el texto "nan".

    for columna in COLUMNAS_TEXTO:
        df[columna] = df[columna].astype("string").str.strip()

        df[columna] = df[columna].replace(
            "",
            pd.NA,
        )

    # ------------------------------------------------------
    # 6. Caracteristicas de antiguedad
    # ------------------------------------------------------

    df["antiguedad_cliente_dias"] = (
        df["fecha_hora_transaccion"] - df["cliente_fecha_alta"]
    ).dt.total_seconds() / 86400

    df["antiguedad_tarjeta_dias"] = (
        df["fecha_hora_transaccion"] - df["tarjeta_fecha_emision"]
    ).dt.total_seconds() / 86400

    df["dias_para_vencimiento"] = (
        df["tarjeta_fecha_vencimiento"] - df["fecha_hora_transaccion"]
    ).dt.total_seconds() / 86400

    # ------------------------------------------------------
    # 7. Orden cronologico
    # ------------------------------------------------------

    df = df.sort_values(
        [
            "card_id",
            "fecha_hora_transaccion",
            "transaction_id",
        ],
        kind="mergesort",
    ).reset_index(drop=True)

    # ------------------------------------------------------
    # 8. Valores infinitos
    # ------------------------------------------------------

    df = df.replace(
        [np.inf, -np.inf],
        np.nan,
    )

    logger.info(
        "Datos limpios: %d filas, %d tarjetas y %d clientes.",
        len(df),
        df["card_id"].nunique(),
        df["customer_id"].nunique(),
    )

    return df


# ==========================================================
# GENERACION DEL DATASET
# ==========================================================

def obtener_dataset_preparado(limite_filas=None):
    """
    Ejecuta la consulta, limpia los datos y construye
    los perfiles historicos de cada tarjeta.
    """

    df_crudo = cargar_transacciones(
        limite_filas=limite_filas,
    )

    df_limpio = limpiar_y_preparar(df_crudo)

    df_con_perfiles = historical_profiles.construir_perfiles(
        df_limpio
    )

    # El CSV queda ordenado cronologicamente de forma global.
    df_con_perfiles = df_con_perfiles.sort_values(
        [
            "fecha_hora_transaccion",
            "card_id",
            "transaction_id",
        ],
        kind="mergesort",
    ).reset_index(drop=True)

    return df_con_perfiles


def generar_csv(limite_filas=None):
    """
    Genera dataset_red_neuronal.csv dentro de la carpeta data.
    """

    df = obtener_dataset_preparado(
        limite_filas=limite_filas,
    )

    df.to_csv(
        ARCHIVO_CSV,
        index=False,
        encoding="utf-8-sig",
    )

    logger.info(
        "CSV generado correctamente: %s",
        ARCHIVO_CSV,
    )

    # Resumen del conjunto de datos.
    distribucion = df["is_fraud"].value_counts().sort_index()

    print("\n========== DATASET GENERADO ==========")
    print(f"Archivo: {ARCHIVO_CSV}")
    print(f"Total de transacciones: {len(df):,}")
    print(f"Clientes: {df['customer_id'].nunique():,}")
    print(f"Tarjetas: {df['card_id'].nunique():,}")
    print(f"Columnas: {len(df.columns)}")

    print("\nDistribucion de la variable objetivo:")

    for clase, cantidad in distribucion.items():
        nombre = "Fraude" if clase == 1 else "Legitima"
        porcentaje = cantidad / len(df) * 100

        print(
            f"{nombre}: {cantidad:,} ({porcentaje:.3f} %)"
        )

    print("\nFechas:")
    print(f"Desde: {df['fecha_hora_transaccion'].min()}")
    print(f"Hasta: {df['fecha_hora_transaccion'].max()}")

    print("======================================\n")

    return df


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    # None genera el CSV con todas las transacciones.
    generar_csv(limite_filas=None)
