from contextlib import asynccontextmanager
from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

import database
from feature_service import obtener_contexto, obtener_historial, construir_variables
from model_service import model_service


@asynccontextmanager
async def lifespan(app: FastAPI):
    model_service.cargar()
    yield


app = FastAPI(title="API de deteccion de fraude", lifespan=lifespan)


class VariablesModeloManuales(BaseModel):
    hours_since_last_txn: float | None = Field(default=None, ge=0)
    txn_count_last_24h: int | None = Field(default=None, ge=0)
    time_of_day_hour: int | None = Field(default=None, ge=0, le=23)
    antiguedad_cliente_dias: float | None = Field(default=None, ge=0)
    antiguedad_tarjeta_dias: float | None = Field(default=None, ge=0)
    dias_para_vencimiento: float | None = None
    gap_horas: float | None = Field(default=None, ge=0)
    hist_conteo_previo: int | None = Field(default=None, ge=0)
    hist_tiene_historial: bool | None = None
    hist_gap_promedio: float | None = Field(default=None, ge=0)
    hist_monto_promedio: float | None = Field(default=None, ge=0)
    hist_monto_std: float | None = Field(default=None, ge=0)
    hist_operaciones_por_dia: float | None = Field(default=None, ge=0)
    hist_ciudad_ya_vista: bool | None = None
    hist_pais_ya_visto: bool | None = None
    hist_categoria_ya_vista: bool | None = None
    hist_hora_ya_vista: bool | None = None
    hist_monto_maximo: float | None = Field(default=None, ge=0)
    hist_lat_anterior: float | None = None
    hist_lon_anterior: float | None = None
    day_of_week: str | None = Field(default=None, min_length=1)
    pos_ciudad: str | None = Field(default=None, min_length=1)
    pos_pais: str | None = Field(default=None, min_length=1)
    nombre_comercio: str | None = Field(default=None, min_length=1)


class SolicitudSimulacion(BaseModel):
    customer_id: int = Field(gt=0)
    card_id: str = Field(min_length=1)
    pos_id: str = Field(min_length=1)
    amount_usd: float = Field(gt=0)
    account_balance_usd: float = Field(ge=0)
    device_type: str = Field(min_length=1)
    channel: str = Field(min_length=1)
    merchant_category: str = Field(min_length=1)
    moneda: str = Field(min_length=1)
    is_new_merchant: int = Field(ge=0, le=1)
    used_vpn: int = Field(ge=0, le=1)
    ip_country_mismatch: int = Field(ge=0, le=1)
    billing_shipping_mismatch: int = Field(ge=0, le=1)
    cvv_retry_count: int = Field(ge=0)
    merchant_risk_score: float | None = Field(default=None, ge=0)
    prior_disputes: int = Field(ge=0)
    distance_from_home_km: float = Field(ge=0)
    velocity_score: float = Field(ge=0)
    fecha_hora_transaccion: datetime | None = None
    variables_modelo: VariablesModeloManuales | None = None


def serializar_fila(fila):
    fila = dict(fila)
    for clave, valor in fila.items():
        if isinstance(valor, Decimal):
            fila[clave] = float(valor)
        elif isinstance(valor, datetime):
            fila[clave] = valor.isoformat()
    return fila


@app.get("/")
def raiz():
    return {"status": "ok", "message": "API de deteccion de fraude operativa"}


@app.get("/health")
def health():
    sql_ok = True
    try:
        database.comprobar_conexion()
    except Exception:
        sql_ok = False
    return {
        "status": "ok" if sql_ok and model_service.cargado else "degradado",
        "sql_server": "connected" if sql_ok else "disconnected",
        "model": "loaded" if model_service.cargado else "not_loaded",
    }


@app.get("/clientes")
def listar_clientes():
    query = text("""
        SELECT customer_id, edad, ciudad_residencia, pais_residencia,
               ingreso_mensual, fecha_alta
        FROM dbo.DimCliente
        ORDER BY customer_id
    """)
    with database.get_engine().connect() as conexion:
        filas = conexion.execute(query).mappings().all()
    return [serializar_fila(fila) for fila in filas]


@app.get("/clientes/{customer_id}")
def obtener_cliente(customer_id: int):
    query = text("""
        SELECT customer_id, edad, ciudad_residencia, pais_residencia,
               ingreso_mensual, fecha_alta
        FROM dbo.DimCliente
        WHERE customer_id = :customer_id
    """)
    with database.get_engine().connect() as conexion:
        fila = conexion.execute(query, {"customer_id": customer_id}).mappings().first()
    if fila is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return serializar_fila(fila)


@app.get("/clientes/{customer_id}/tarjetas")
def listar_tarjetas(customer_id: int):
    query = text("""
        SELECT t.card_id, t.customer_id, t.card_type, t.limite_credito,
               t.fecha_emision, t.fecha_vencimiento, t.activa,
               CASE WHEN b.bloqueada = 1 THEN 1 ELSE 0 END AS bloqueada
        FROM dbo.DimTarjeta AS t
        LEFT JOIN dbo.SimBloqueoTarjeta AS b ON b.card_id = t.card_id
        WHERE t.customer_id = :customer_id
        ORDER BY t.card_id
    """)
    with database.get_engine().connect() as conexion:
        filas = conexion.execute(query, {"customer_id": customer_id}).mappings().all()
    return [serializar_fila(fila) for fila in filas]


@app.get("/comercios")
def listar_comercios():
    query = text("""
        SELECT comercio_id, nombre_comercio, categoria, ciudad, pais, nivel_riesgo
        FROM dbo.DimComercio
        ORDER BY comercio_id
    """)
    with database.get_engine().connect() as conexion:
        filas = conexion.execute(query).mappings().all()
    return [serializar_fila(fila) for fila in filas]


@app.get("/puntos-venta")
def listar_puntos_venta():
    query = text("""
        SELECT p.pos_id, p.comercio_id, p.ciudad, p.pais,
               p.latitud, p.longitud,
               c.nombre_comercio, c.categoria
        FROM dbo.DimPOS AS p
        LEFT JOIN dbo.DimComercio AS c
            ON p.comercio_id = c.comercio_id
        ORDER BY p.pos_id
    """)
    with database.get_engine().connect() as conexion:
        filas = conexion.execute(query).mappings().all()
    return [serializar_fila(fila) for fila in filas]


@app.get("/alertas")
def listar_alertas(
    customer_id: int | None = Query(default=None),
    card_id: str | None = Query(default=None),
    decision: str | None = Query(default=None),
):
    condiciones = []
    parametros = {}
    if customer_id is not None:
        condiciones.append("t.customer_id = :customer_id")
        parametros["customer_id"] = customer_id
    if card_id is not None:
        condiciones.append("t.card_id = :card_id")
        parametros["card_id"] = card_id
    if decision is not None:
        condiciones.append("t.decision = :decision")
        parametros["decision"] = decision

    where = " AND ".join(condiciones)
    if where:
        where = " WHERE " + where
    query = text("""
        SELECT TOP (100)
               a.alerta_id, t.transaction_simulada_id, t.customer_id,
               t.card_id, t.decision, t.risk_score,
               COALESCE(a.estado, m.status, t.message_status) AS estado,
               COALESCE(m.fecha_hora, t.fecha_hora) AS fecha_hora,
               COALESCE(m.message, t.description) AS description,
               COALESCE(m.status, t.message_status) AS message_status,
               t.amount_usd
        FROM dbo.SimTransaccion AS t
        LEFT JOIN dbo.SimMensaje AS m
            ON m.transaction_simulada_id = t.transaction_simulada_id
        LEFT JOIN dbo.SimAlerta AS a
            ON a.transaction_simulada_id = t.transaction_simulada_id
    """ + where + """
        ORDER BY COALESCE(m.fecha_hora, t.fecha_hora) DESC
    """)
    try:
        with database.get_engine().connect() as conexion:
            filas = conexion.execute(query, parametros).mappings().all()
        return [serializar_fila(fila) for fila in filas]
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="La tabla de simulacion no esta disponible",
        )


DIA_SEMANAL = {
    0: "Lunes",
    1: "Martes",
    2: "Miercoles",
    3: "Jueves",
    4: "Viernes",
    5: "Sabado",
    6: "Domingo",
}


@app.post("/transacciones/simular")
def simular(solicitud: SolicitudSimulacion):
    if not model_service.cargado:
        raise HTTPException(status_code=503, detail="Modelo no disponible")

    fecha = solicitud.fecha_hora_transaccion or datetime.now()
    if fecha.tzinfo is not None:
        fecha = fecha.astimezone(timezone.utc).replace(tzinfo=None)
    try:
        contexto = obtener_contexto(
            solicitud.customer_id,
            solicitud.card_id,
            solicitud.pos_id,
        )
    except LookupError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception:
        raise HTTPException(status_code=503, detail="No fue posible consultar SQL Server")

    if not bool(contexto["activa"]):
        raise HTTPException(status_code=409, detail="La tarjeta esta inactiva")

    try:
        with database.get_engine().connect() as conexion:
            bloqueo = conexion.execute(text("""
                SELECT bloqueada
                FROM dbo.SimBloqueoTarjeta
                WHERE card_id = :card_id
            """), {"card_id": solicitud.card_id}).scalar()
    except Exception:
        bloqueo = None

    if bloqueo:
        raise HTTPException(status_code=409, detail="La tarjeta esta bloqueada")

    try:
        historial = obtener_historial(solicitud.card_id, fecha)
    except Exception:
        raise HTTPException(status_code=503, detail="No fue posible consultar el historial")

    merchant_risk = solicitud.merchant_risk_score
    if merchant_risk is None:
        merchant_risk = contexto["nivel_riesgo"]
    if merchant_risk is None:
        raise HTTPException(
            status_code=422,
            detail="No fue posible obtener merchant_risk_score",
        )

    datos = solicitud.model_dump(exclude={"variables_modelo"})
    datos.update({
        "fecha_hora_transaccion": fecha,
        "merchant_risk_score": float(merchant_risk),
        "time_of_day_hour": fecha.hour,
        "day_of_week": DIA_SEMANAL[fecha.weekday()],
    })

    variables = construir_variables(datos, contexto, historial)
    if solicitud.variables_modelo is not None:
        variables.update(solicitud.variables_modelo.model_dump(exclude_none=True))
    frame = pd.DataFrame([variables], columns=model_service.variables)

    pipeline = model_service.modelo
    clase_fraude = list(pipeline.classes_).index(1)
    riesgo = float(pipeline.predict_proba(frame)[:, clase_fraude][0])

    if riesgo < model_service.umbral_revision:
        decision = "APPROVE"
    elif riesgo < model_service.umbral_bloqueo:
        decision = "REVIEW"
    else:
        decision = "REJECT_AND_BLOCK"

    card_status = "BLOCKED" if decision == "REJECT_AND_BLOCK" else "ACTIVE"
    if decision == "APPROVE":
        message = "Transaccion aprobada."
        message_status = "SENT"
    elif decision == "REVIEW":
        message = "Transaccion rechazada. Pendiente de revision."
        message_status = "PENDING"
    else:
        message = "Transaccion rechazada. Tarjeta bloqueada."
        message_status = "PENDING"

    try:
        engine = database.get_engine()
        with engine.begin() as conexion:
            fila_id = conexion.execute(text("""
                INSERT INTO dbo.SimTransaccion (
                    customer_id, card_id, pos_id, amount_usd, risk_score,
                    decision, fecha_hora, message_status, description
                )
                OUTPUT INSERTED.transaction_simulada_id
                VALUES (
                    :customer_id, :card_id, :pos_id, :amount_usd, :risk_score,
                    :decision, :fecha_hora, :message_status, :description
                )
            """), {
                "customer_id": solicitud.customer_id,
                "card_id": solicitud.card_id,
                "pos_id": solicitud.pos_id,
                "amount_usd": solicitud.amount_usd,
                "risk_score": riesgo,
                "decision": decision,
                "fecha_hora": fecha,
                "message_status": message_status,
                "description": message,
            }).scalar_one()

            if decision in ("REVIEW", "REJECT_AND_BLOCK"):
                conexion.execute(text("""
                    INSERT INTO dbo.SimAlerta (
                        transaction_simulada_id, customer_id, card_id,
                        decision, risk_score, estado, fecha_hora, description
                    )
                    VALUES (
                        :transaction_id, :customer_id, :card_id,
                        :decision, :risk_score, :estado, :fecha_hora, :description
                    )
                """), {
                    "transaction_id": fila_id,
                    "customer_id": solicitud.customer_id,
                    "card_id": solicitud.card_id,
                    "decision": decision,
                    "risk_score": riesgo,
                    "estado": "PENDING",
                    "fecha_hora": fecha,
                    "description": message,
                })

            if decision == "REJECT_AND_BLOCK":
                existe = conexion.execute(text("""
                    SELECT 1 FROM dbo.SimBloqueoTarjeta WHERE card_id = :card_id
                """), {"card_id": solicitud.card_id}).first()
                if existe:
                    conexion.execute(text("""
                        UPDATE dbo.SimBloqueoTarjeta
                        SET customer_id = :customer_id, bloqueada = 1,
                            fecha_bloqueo = :fecha_hora, reason = :reason
                        WHERE card_id = :card_id
                    """), {
                        "card_id": solicitud.card_id,
                        "customer_id": solicitud.customer_id,
                        "fecha_hora": fecha,
                        "reason": message,
                    })
                else:
                    conexion.execute(text("""
                        INSERT INTO dbo.SimBloqueoTarjeta (
                            card_id, customer_id, bloqueada, fecha_bloqueo, reason
                        )
                        VALUES (
                            :card_id, :customer_id, 1, :fecha_hora, :reason
                        )
                    """), {
                        "card_id": solicitud.card_id,
                        "customer_id": solicitud.customer_id,
                        "fecha_hora": fecha,
                        "reason": message,
                    })

            conexion.execute(text("""
                INSERT INTO dbo.SimMensaje (
                    transaction_simulada_id, status, message, fecha_hora
                )
                VALUES (
                    :transaction_id, :status, :message, :fecha_hora
                )
            """), {
                "transaction_id": fila_id,
                "status": message_status,
                "message": message,
                "fecha_hora": fecha,
            })
    except Exception:
        raise HTTPException(
            status_code=503,
            detail="No fue posible registrar la simulacion",
        )

    return {
        "success": True,
        "transaction_id": fila_id,
        "customer_id": solicitud.customer_id,
        "card_id": solicitud.card_id,
        "amount_usd": round(solicitud.amount_usd, 2),
        "risk_score": round(riesgo, 6),
        "decision": decision,
        "card_status": card_status,
        "message_status": message_status,
        "message": message,
        "fecha_hora": fecha.isoformat(),
    }
