from decimal import Decimal

from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel, Field

from negocio.servicos.cardapio_service import CardapioService
from persistencia.repositorios.cardapio_repository import CardapioRepository


router = APIRouter()


class PrecoRequest(BaseModel):
    preco: Decimal = Field(gt=0)


def obter_cardapio_service(request: Request):
    repository = CardapioRepository(request.app.state.db_pool)
    return CardapioService(repository)


@router.get("/produtos")
def listar_produtos(request: Request):
    service = obter_cardapio_service(request)

    return service.listar_bebidas()


@router.put("/operador/produtos/{id}/preco")
def alterar_preco(id: int, dados: PrecoRequest, request: Request):
    service = obter_cardapio_service(request)

    try:
        bebida = service.alterar_preco(id, dados.preco)
        return bebida

    except LookupError as erro:
        raise HTTPException(status_code=404, detail=str(erro))

    except ValueError as erro:
        raise HTTPException(status_code=400, detail=str(erro))