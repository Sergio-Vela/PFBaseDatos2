from datetime import datetime
from math import inf

import numpy as np
import pandas as pd
from sqlalchemy import text

from database import get_engine


RADIO_TIERRA_KM = 6371.0


def haversine_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, [lat1, lon1, lat2, lon2])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = (
        np.sin(dlat / 2.0) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2.0) ** 2
    )
    c = 2 * np.arcsin(np.clip(np.sqrt(a), 0, 1))
    return RADIO_TIERRA_KM * c


def obtener_contexto(customer_id: int, card_id: str, pos_id: str):
    query = text("""
        SELECT
            c.customer_id, c.edad, c.ciudad_residencia,
            c.pais_residencia, c.fecha_alta,
            t.card_id, t.card_type, t.fecha_emision,
            t.fecha_vencimiento, t.activa,
            p.pos_id, p.ciudad AS pos_ciudad, p.pais AS pos_pais,
            p.latitud AS pos_latitud, p.longitud AS pos_longitud,
            co.nombre_comercio, co.nivel_riesgo
        FROM dbo.DimTarjeta AS t
        INNER JOIN dbo.DimCliente AS c
            ON t.customer_id = c.customer_id
        INNER JOIN dbo.DimPOS AS p
            ON p.pos_id = :pos_id
        LEFT JOIN dbo.DimComercio AS co
            ON p.comercio_id = co.comercio_id
        WHERE t.card_id = :card_id AND t.customer_id = :customer_id
    """)
    with get_engine().connect() as conexion:
        fila = conexion.execute(query, {
            "pos_id": pos_id,
            "card_id": card_id,
            "customer_id": customer_id,
        }).mappings().first()
    if fila is None:
        raise LookupError("La tarjeta no existe para el cliente y POS indicados")
    return dict(fila)


def obtener_historial(card_id: str, fecha_hora: datetime):
    query = text("""
        SELECT
            fecha_hora_transaccion,
            amount_usd,
            t.pos_id,
            merchant_category,
            time_of_day_hour,
            p.ciudad AS pos_ciudad,
            p.pais AS pos_pais,
            p.latitud AS pos_latitud,
            p.longitud AS pos_longitud
        FROM dbo.FactTransaccion AS t
        LEFT JOIN dbo.DimPOS AS p ON t.pos_id = p.pos_id
        WHERE t.card_id = :card_id
          AND t.fecha_hora_transaccion < :fecha_hora
        ORDER BY t.fecha_hora_transaccion ASC
    """)
    with get_engine().connect() as conexion:
        filas = conexion.execute(query, {
            "card_id": card_id,
            "fecha_hora": fecha_hora,
        }).mappings().all()
    return pd.DataFrame([dict(fila) for fila in filas])


def construir_variables(datos: dict, contexto: dict, historial: pd.DataFrame):
    fecha = datos["fecha_hora_transaccion"]
    n_prev = len(historial)

    if n_prev:
        fechas = pd.to_datetime(
            historial["fecha_hora_transaccion"],
            errors="coerce",
            utc=True,
        ).dt.tz_localize(None)
        montos = pd.to_numeric(historial["amount_usd"], errors="coerce")
        fechas_validas = fechas.dropna()
        montos_validos = montos.dropna()

        ultima_fecha = fechas_validas.max() if not fechas_validas.empty else pd.NaT
        hours_since = (
            (pd.Timestamp(fecha) - ultima_fecha).total_seconds() / 3600.0
            if pd.notna(ultima_fecha) else np.nan
        )
        inicio = pd.Timestamp(fecha) - pd.Timedelta(hours=24)
        txn_24 = int(fechas_validas.apply(lambda x: inicio <= x < pd.Timestamp(fecha)).sum())

        promedio = float(montos_validos.mean()) if not montos_validos.empty else np.nan
        std = float(montos_validos.std(ddof=0)) if not montos_validos.empty else np.nan
        maximo = float(montos_validos.max()) if not montos_validos.empty else np.nan

        if len(fechas_validas) >= 2:
            gaps = fechas_validas.sort_values().diff().dt.total_seconds().dropna() / 3600.0
            hist_gap = float(gaps[gaps >= 0].mean()) if len(gaps) else np.nan
            primera = fechas_validas.min()
            anterior = fechas_validas.max()
            dias_desde_primera = max(
                (anterior - primera).total_seconds() / 86400.0,
                1 / 24,
            )
            ops_dia = n_prev / dias_desde_primera
        else:
            hist_gap = np.nan
            ops_dia = np.nan

        lat_anterior = float(historial.iloc[-1]["pos_latitud"]) if pd.notna(historial.iloc[-1]["pos_latitud"]) else np.nan
        lon_anterior = float(historial.iloc[-1]["pos_longitud"]) if pd.notna(historial.iloc[-1]["pos_longitud"]) else np.nan
    else:
        hours_since = np.nan
        txn_24 = 0
        hist_gap = np.nan
        promedio = np.nan
        std = np.nan
        maximo = np.nan
        ops_dia = np.nan
        lat_anterior = np.nan
        lon_anterior = np.nan

    if contexto["fecha_alta"] is not None:
        antiguedad_cliente = (
            pd.Timestamp(fecha) - pd.Timestamp(contexto["fecha_alta"])
        ).total_seconds() / 86400.0
    else:
        antiguedad_cliente = np.nan
    if contexto["fecha_emision"] is not None:
        antiguedad_tarjeta = (
            pd.Timestamp(fecha) - pd.Timestamp(contexto["fecha_emision"])
        ).total_seconds() / 86400.0
    else:
        antiguedad_tarjeta = np.nan
    if contexto["fecha_vencimiento"] is not None:
        dias_vencimiento = (
            pd.Timestamp(contexto["fecha_vencimiento"]) - pd.Timestamp(fecha)
        ).total_seconds() / 86400.0
    else:
        dias_vencimiento = np.nan

    gap_horas = (
        (pd.Timestamp(fecha) - pd.Timestamp(historial.iloc[-1]["fecha_hora_transaccion"])).total_seconds() / 3600.0
        if n_prev else np.nan
    )

    def visto(columna, valor):
        if not n_prev or columna not in historial:
            return False
        serie = historial[columna].astype("object")
        return bool((serie == valor).any())

    nombre_comercio = contexto["nombre_comercio"]
    variables = {
        "amount_usd": datos["amount_usd"],
        "account_balance_usd": datos["account_balance_usd"],
        "is_new_merchant": datos["is_new_merchant"],
        "used_vpn": datos["used_vpn"],
        "ip_country_mismatch": datos["ip_country_mismatch"],
        "billing_shipping_mismatch": datos["billing_shipping_mismatch"],
        "cvv_retry_count": datos["cvv_retry_count"],
        "merchant_risk_score": datos["merchant_risk_score"],
        "prior_disputes": datos["prior_disputes"],
        "hours_since_last_txn": hours_since,
        "txn_count_last_24h": txn_24,
        "distance_from_home_km": datos["distance_from_home_km"],
        "velocity_score": datos["velocity_score"],
        "time_of_day_hour": datos["time_of_day_hour"],
        "antiguedad_cliente_dias": antiguedad_cliente,
        "antiguedad_tarjeta_dias": antiguedad_tarjeta,
        "dias_para_vencimiento": dias_vencimiento,
        "gap_horas": gap_horas,
        "hist_conteo_previo": n_prev,
        "hist_tiene_historial": n_prev > 0,
        "hist_gap_promedio": hist_gap,
        "hist_monto_promedio": promedio,
        "hist_monto_std": std,
        "hist_operaciones_por_dia": ops_dia,
        "hist_ciudad_ya_vista": visto("pos_ciudad", contexto["pos_ciudad"]),
        "hist_pais_ya_visto": visto("pos_pais", contexto["pos_pais"]),
        "hist_categoria_ya_vista": visto("merchant_category", datos["merchant_category"]),
        "hist_hora_ya_vista": visto("time_of_day_hour", datos["time_of_day_hour"]),
        "hist_monto_maximo": maximo,
        "hist_lat_anterior": lat_anterior,
        "hist_lon_anterior": lon_anterior,
        "merchant_category": datos["merchant_category"],
        "channel": datos["channel"],
        "device_type": datos["device_type"],
        "moneda": datos["moneda"],
        "day_of_week": datos["day_of_week"],
        "pos_ciudad": contexto["pos_ciudad"],
        "pos_pais": contexto["pos_pais"],
        "nombre_comercio": nombre_comercio,
    }
    return variables
