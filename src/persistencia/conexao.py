from mysql.connector.pooling import MySQLConnectionPool

from config import DB_CONFIG


def criar_pool():
    return MySQLConnectionPool(
        pool_name="maquina_cafe_pool",
        pool_size=5,
        **DB_CONFIG
    )