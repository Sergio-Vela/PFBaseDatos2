# -*- coding: utf-8 -*-

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')

# ==========================================================
# Conexion a SQL Server
# ==========================================================

DB_DRIVER = os.getenv('DB_DRIVER', 'ODBC Driver 18 for SQL Server')
DB_SERVER = os.getenv('DB_SERVER', 'localhost')
DB_DATABASE = os.getenv('DB_DATABASE', 'Fraude_Mart')

# Autenticacion de Windows o SQL Server
DB_TRUSTED_CONNECTION = os.getenv('DB_TRUSTED_CONNECTION', 'yes')
DB_UID = os.getenv('DB_UID', '')
DB_PWD = os.getenv('DB_PWD', '')

DB_ENCRYPT = os.getenv('DB_ENCRYPT', 'no')
DB_TRUST_SERVER_CERTIFICATE = os.getenv(
    'DB_TRUST_SERVER_CERTIFICATE', 'yes'
)
