import urllib.parse

from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

import config


_engine = None


def construir_cadena_odbc() -> str:
    partes = [
        f"DRIVER={{{config.SQL_DRIVER}}}",
        f"SERVER={config.SQL_SERVER}",
        f"DATABASE={config.SQL_DATABASE}",
    ]

    if config.SQL_USERNAME:
        partes.append(f"UID={config.SQL_USERNAME}")
        partes.append(f"PWD={config.SQL_PASSWORD}")
    else:
        partes.append(f"Trusted_Connection={config.SQL_TRUSTED_CONNECTION}")

    partes.extend(["Encrypt=yes", "TrustServerCertificate=yes"])
    return ";".join(partes) + ";"


def get_engine():
    global _engine
    if _engine is None:
        cadena = urllib.parse.quote_plus(construir_cadena_odbc())
        _engine = create_engine(
            "mssql+pyodbc:///?odbc_connect=" + cadena,
            poolclass=NullPool,
        )
    return _engine


def comprobar_conexion() -> bool:
    with get_engine().connect() as conexion:
        conexion.execute(text("SELECT 1"))
    return True
