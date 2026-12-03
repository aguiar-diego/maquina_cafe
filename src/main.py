import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI

from persistencia.conexao import criar_pool
from endpoints.endpoints import router


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = criar_pool()

    conexao = app.state.db_pool.get_connection()

    try:
        cursor = conexao.cursor()
        cursor.execute("SELECT DATABASE()")
        print(f"Conectado ao banco: {cursor.fetchone()[0]}")
        cursor.close()

    finally:
        conexao.close()

    yield

    print("Encerrando API...")


app = FastAPI(
    title="API Máquina de Café",
    lifespan=lifespan
)

app.include_router(router)


@app.get("/status")
def status():
    return {"mensagem": "API funcionando"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )