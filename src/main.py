from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError

try:
    from .endpoints.endpoints import (
        router,
        tratar_erro_negocio,
        tratar_erro_pydantic,
        tratar_erro_validacao,
    )
    from .negocio.erros import ErroNegocio
    from .persistencia.conexao import criar_pool, fechar_pool, inicializar_banco
except ImportError:
    from endpoints.endpoints import (
        router,
        tratar_erro_negocio,
        tratar_erro_pydantic,
        tratar_erro_validacao,
    )
    from negocio.erros import ErroNegocio
    from persistencia.conexao import criar_pool, fechar_pool, inicializar_banco


@asynccontextmanager
async def lifespan(app: FastAPI):
    pool = criar_pool()
    app.state.db_pool = pool
    try:
        inicializar_banco(pool)
        yield
    finally:
        fechar_pool(pool)


app = FastAPI(title="API Máquina de Café", lifespan=lifespan)

app.include_router(router)


@app.exception_handler(ValueError)
async def manipular_valor_invalido(
    request: Request,
    erro: ValueError,
):
    return await tratar_erro_validacao(request, erro)


@app.exception_handler(RequestValidationError)
async def manipular_validacao(
    request: Request,
    erro: RequestValidationError,
):
    return await tratar_erro_pydantic(request, erro)


@app.exception_handler(ErroNegocio)
async def manipular_erro_negocio(
    request: Request,
    erro: ErroNegocio,
):
    return await tratar_erro_negocio(request, erro)


@app.get("/status")
def status(request: Request):
    try:
        from .endpoints.endpoints import obter_service
    except ImportError:
        from endpoints.endpoints import obter_service
    return obter_service(request).consultar_maquina()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8000,
        app_dir=str(Path(__file__).resolve().parent),
        reload=True,
    )
