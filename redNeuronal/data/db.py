# -*- coding: utf-8 -*-

import logging
import urllib.parse

import pandas as pd
import pyodbc
import sqlalchemy

import config

logger = logging.getLogger(__name__)

_engine = None


def _build_connection_string():
    partes = [
        f"DRIVER={{{config.DB_DRIVER}}}",
        f"SERVER={config.DB_SERVER}",
        f"DATABASE={config.DB_DATABASE}",
    ]

    if config.DB_UID:
        # Autenticacion SQL (usuario/clave via variables de entorno).
        partes.append(f"UID={config.DB_UID}")
        partes.append(f"PWD={config.DB_PWD}")
    else:
        # Autenticacion de Windows (por defecto en este proyecto).
        partes.append(f"Trusted_Connection={config.DB_TRUSTED_CONNECTION}")

    partes.append(f"Encrypt={config.DB_ENCRYPT}")
    partes.append(f"TrustServerCertificate={config.DB_TRUST_SERVER_CERTIFICATE}")
    return ';'.join(partes) + ';'


def get_connection(timeout=30):
    """Abre y devuelve una conexion pyodbc a Fraude_Mart."""
    conn_str = _build_connection_string()
    try:
        cn = pyodbc.connect(conn_str, timeout=timeout)
        logger.info("Conexion a SQL Server establecida (%s / %s)", config.DB_SERVER, config.DB_DATABASE)
        return cn
    except pyodbc.Error:
        logger.exception("No se pudo conectar a SQL Server con la cadena configurada.")
        raise


def get_engine():
    """Devuelve (y reutiliza) un Engine de SQLAlchemy sobre la misma cadena pyodbc."""
    global _engine
    if _engine is None:
        conn_str = _build_connection_string()
        url = 'mssql+pyodbc:///?odbc_connect=' + urllib.parse.quote_plus(conn_str)
        _engine = sqlalchemy.create_engine(url)
    return _engine


def read_sql(query, params=None):
    """Ejecuta una consulta SELECT y devuelve un DataFrame (via SQLAlchemy)."""
    return pd.read_sql(sqlalchemy.text(query), get_engine(), params=params)


def execute_many(query, filas, batch_size=500):
    """
    Ejecuta una sentencia parametrizada (INSERT) para una lista de tuplas.
    Se usa transaccion explicita y commit al final de cada lote para evitar
    insertar registros parciales si ocurre un error.
    """
    if not filas:
        logger.info("No hay filas para insertar; se omite la operacion.")
        return 0

    insertadas = 0
    with get_connection() as cn:
        cursor = cn.cursor()
        cursor.fast_executemany = True
        try:
            for inicio in range(0, len(filas), batch_size):
                lote = filas[inicio:inicio + batch_size]
                cursor.executemany(query, lote)
                cn.commit()
                insertadas += len(lote)
                logger.info("Lote insertado: %d/%d filas", insertadas, len(filas))
        except pyodbc.Error:
            cn.rollback()
            logger.exception("Error insertando filas; se revirtio la transaccion del lote actual.")
            raise
    return insertadas
