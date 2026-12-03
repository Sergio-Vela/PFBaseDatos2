
# -*- coding: utf-8 -*-

import logging

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

RADIO_TIERRA_KM = 6371.0


def _haversine_km(lat1, lon1, lat2, lon2):
    """
    Calcula la distancia en kilometros entre dos ubicaciones
    geograficas utilizando sus coordenadas.
    """

    lat1, lon1, lat2, lon2 = map(
        np.radians,
        [lat1, lon1, lat2, lon2],
    )

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        np.sin(dlat / 2.0) ** 2
        + np.cos(lat1)
        * np.cos(lat2)
        * np.sin(dlon / 2.0) ** 2
    )

    c = 2 * np.arcsin(
        np.clip(np.sqrt(a), 0, 1)
    )

    return RADIO_TIERRA_KM * c


def construir_perfiles(df):
    """
    Recibe transacciones limpias y ordenadas por tarjeta y fecha.

    Construye caracteristicas historicas utilizando exclusivamente
    transacciones anteriores de la misma tarjeta.

    No utiliza:
        - is_fraud.
        - estado de la transaccion actual.
        - reglas de negocio.
        - resultados de Isolation Forest.
    """

    df = df.copy()

    # Garantizar el orden cronologico por tarjeta.
    df = df.sort_values(
        [
            "card_id",
            "fecha_hora_transaccion",
            "transaction_id",
        ],
        kind="mergesort",
    ).reset_index(drop=True)

    g = df.groupby(
        "card_id",
        sort=False,
    )

    # ======================================================
    # 1. POSICION DENTRO DEL HISTORIAL DE LA TARJETA
    # ======================================================

    df["hist_conteo_previo"] = g.cumcount()

    df["hist_tiene_historial"] = (
        df["hist_conteo_previo"] > 0
    )

    # ======================================================
    # 2. TIEMPO DESDE LA TRANSACCION ANTERIOR
    # ======================================================

    df["hist_fecha_anterior"] = (
        g["fecha_hora_transaccion"].shift(1)
    )

    df["gap_horas"] = (
        df["fecha_hora_transaccion"]
        - df["hist_fecha_anterior"]
    ).dt.total_seconds() / 3600.0

    # Promedio de intervalos anteriores.
    suma_gaps = (
        df.groupby("card_id", sort=False)["gap_horas"]
        .transform(lambda s: s.fillna(0).cumsum())
    )

    conteo_gaps = (
        df.groupby("card_id", sort=False)["gap_horas"]
        .transform(lambda s: s.notna().cumsum())
    )

    df["hist_gap_promedio"] = np.where(
        conteo_gaps > 1,
        (
            suma_gaps - df["gap_horas"].fillna(0)
        ) / (conteo_gaps - 1),
        np.nan,
    )

    # ======================================================
    # 3. PERFIL HISTORICO DE MONTOS
    # ======================================================

    suma_montos = (
        df.groupby("card_id", sort=False)["amount_usd"]
        .transform(lambda s: s.cumsum())
    )

    suma_cuadrados = (
        df.groupby("card_id", sort=False)["amount_usd"]
        .transform(lambda s: (s ** 2).cumsum())
    )

    n_prev = df["hist_conteo_previo"]

    suma_anterior = suma_montos - df["amount_usd"]

    suma_cuadrados_anterior = (
        suma_cuadrados - df["amount_usd"] ** 2
    )

    with np.errstate(invalid="ignore", divide="ignore"):
        promedio_anterior = (
            suma_anterior / n_prev.replace(0, np.nan)
        )

        varianza_anterior = (
            suma_cuadrados_anterior
            / n_prev.replace(0, np.nan)
            - promedio_anterior ** 2
        )

    varianza_anterior = np.clip(
        varianza_anterior,
        0,
        None,
    )

    df["hist_monto_promedio"] = promedio_anterior

    df["hist_monto_std"] = np.sqrt(
        varianza_anterior
    )

    df["hist_monto_maximo"] = (
        df.groupby("card_id", sort=False)["amount_usd"]
        .transform(lambda s: s.shift(1).cummax())
    )

    # ======================================================
    # 4. FRECUENCIA HISTORICA DE OPERACIONES
    # ======================================================

    df["hist_primera_fecha_tarjeta"] = (
        df.groupby("card_id", sort=False)[
            "fecha_hora_transaccion"
        ].transform("first")
    )

    dias_desde_primera = (
        df["hist_fecha_anterior"]
        - df["hist_primera_fecha_tarjeta"]
    ).dt.total_seconds() / 86400.0

    dias_desde_primera = dias_desde_primera.clip(
        lower=1 / 24
    )

    df["hist_operaciones_por_dia"] = np.where(
        n_prev > 0,
        n_prev / dias_desde_primera,
        np.nan,
    )

    # ======================================================
    # 5. UBICACIONES, CATEGORIAS Y HORARIOS YA UTILIZADOS
    # ======================================================

    df["hist_ciudad_ya_vista"] = (
        df.groupby(
            ["card_id", "pos_ciudad"],
            dropna=False,
        ).cumcount() > 0
    )

    df["hist_pais_ya_visto"] = (
        df.groupby(
            ["card_id", "pos_pais"],
            dropna=False,
        ).cumcount() > 0
    )

    df["hist_categoria_ya_vista"] = (
        df.groupby(
            ["card_id", "merchant_category"],
            dropna=False,
        ).cumcount() > 0
    )

    df["hist_hora_ya_vista"] = (
        df.groupby(
            ["card_id", "time_of_day_hour"],
            dropna=False,
        ).cumcount() > 0
    )

    # ======================================================
    # 6. UBICACION DE LA TRANSACCION ANTERIOR
    # ======================================================

    df["hist_lat_anterior"] = (
        df.groupby("card_id", sort=False)["pos_latitud"].shift(1)
    )

    df["hist_lon_anterior"] = (
        df.groupby("card_id", sort=False)["pos_longitud"].shift(1)
    )

    df["distancia_viaje_km"] = _haversine_km(
        df["hist_lat_anterior"],
        df["hist_lon_anterior"],
        df["pos_latitud"],
        df["pos_longitud"],
    )

    # ======================================================
    # 7. VELOCIDAD IMPLICITA ENTRE TRANSACCIONES
    # ======================================================

    with np.errstate(invalid="ignore", divide="ignore"):
        df["velocidad_implicita_kmh"] = np.where(
            df["gap_horas"] > 0,
            df["distancia_viaje_km"] / df["gap_horas"],
            np.where(
                df["distancia_viaje_km"] > 0,
                np.inf,
                0.0,
            ),
        )

    # Los infinitos se convierten en nulos para su tratamiento
    # posterior dentro del pipeline de entrenamiento.
    df["velocidad_implicita_kmh"] = (
        df["velocidad_implicita_kmh"].replace(
            [np.inf, -np.inf],
            np.nan,
        )
    )

    # ======================================================
    # 8. LIMPIEZA DE COLUMNAS AUXILIARES
    # ======================================================

    # hist_fecha_anterior y hist_primera_fecha_tarjeta se
    # conservan porque pueden ser utiles para analizar el CSV.
    # No se calcula una racha de rechazos porque depende de
    # estados anteriores que no necesariamente estaran
    # disponibles en una evaluacion real.

    n_total = len(df)

    n_con_historial = int(
        df["hist_tiene_historial"].sum()
    )

    logger.info(
        "Perfiles historicos construidos: %d de %d transacciones tienen historial.",
        n_con_historial,
        n_total,
    )

    return df
