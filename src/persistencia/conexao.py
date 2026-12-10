from contextlib import contextmanager
from pathlib import Path

from mysql.connector.pooling import MySQLConnectionPool

try:
    from ..config import DB_CONFIG
except ImportError:
    from config import DB_CONFIG


def criar_pool():
    return MySQLConnectionPool(
        pool_name="maquina_cafe_pool",
        pool_size=5,
        **DB_CONFIG
    )


def fechar_pool(pool):
    if hasattr(pool, "close"):
        pool.close()
    elif hasattr(pool, "_remove_connections"):
        pool._remove_connections()


def inicializar_banco(pool):
    script = Path(__file__).resolve().parents[2] / "database" / "init.sql"
    conexao = pool.get_connection()
    cursor = conexao.cursor(buffered=True)
    try:
        for comando in script.read_text(encoding="utf-8").split(";"):
            if comando.strip():
                cursor.execute(comando)
                while cursor.nextset():
                    pass
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        cursor.close()
        conexao.close()


@contextmanager
def transacao(pool):
    conexao = pool.get_connection()
    try:
        yield conexao
        conexao.commit()
    except Exception:
        conexao.rollback()
        raise
    finally:
        conexao.close()