import os
import getpass
import psycopg
from dotenv import load_dotenv

load_dotenv()  # Carga .env si existe; en Debian sin .env sigue igual


def obtener_config_db() -> dict:
    """
    Lee la configuración de conexión desde variables de entorno.
    Sin variables definidas, se conecta por el socket local con el usuario de Linux.
    """
    return {
        "host": os.getenv("DB_HOST"),
        "port": os.getenv("DB_PORT"),
        "dbname": os.getenv("DB_NAME", "sistema_pl"),
        "user": os.getenv("DB_USER", getpass.getuser()),
        "password": os.getenv("DB_PASSWORD"),
    }


def obtener_conexion():
    """Abre y retorna una nueva conexión a PostgreSQL."""
    cfg = obtener_config_db()
    return psycopg.connect(
        host=cfg["host"],
        port=cfg["port"],
        dbname=cfg["dbname"],
        user=cfg["user"],
        password=cfg["password"],
    )


def probar_conexion() -> bool:
    """Verifica que la conexión a la base de datos responda."""
    with obtener_conexion() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1;")
            fila = cur.fetchone()
            return fila is not None and fila[0] == 1