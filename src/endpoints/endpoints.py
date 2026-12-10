import hmac
import secrets
from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

try:
    from ..config import OPERATOR_PASSWORD, OPERATOR_USERNAME
    from ..negocio.erros import (
        CapacidadeExcedida,
        CreditoInsuficiente,
        ErroNegocio,
        EstoqueInsuficiente,
        MaquinaForaDeManutencao,
        MaquinaIndisponivel,
        MaquinaOcupada,
        PedidoNaoCancelavel,
        RecursoNaoEncontrado,
        TransicaoInvalida,
    )
    from ..negocio.servicos.servicos import CafeService
except ImportError:
    from config import OPERATOR_PASSWORD, OPERATOR_USERNAME
    from negocio.erros import (
        CapacidadeExcedida,
        CreditoInsuficiente,
        ErroNegocio,
        EstoqueInsuficiente,
        MaquinaForaDeManutencao,
        MaquinaIndisponivel,
        MaquinaOcupada,
        PedidoNaoCancelavel,
        RecursoNaoEncontrado,
        TransicaoInvalida,
    )
    from negocio.servicos.servicos import CafeService


router = APIRouter()


class CreditoRequest(BaseModel):
    denominacao: Decimal = Field(gt=0)


class PrecoRequest(BaseModel):
    preco: Decimal = Field(gt=0)


class PedidoRequest(BaseModel):
    produto_id: int = Field(gt=0)
    quantidade_acucar: int = Field(default=0, ge=0, le=3)


class ReabastecimentoRequest(BaseModel):
    quantidade: int = Field(gt=0)


class LoginRequest(BaseModel):
    usuario: str
    senha: str


def obter_service(request: Request):
    return CafeService(request.app.state.db_pool)


def operador_autenticado(
    request: Request,
    authorization: str | None = Header(default=None),
):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401, detail="Autenticação de operador necessária."
        )
    token = authorization[7:]
    esperado = getattr(request.app.state, "operator_token", "")
    token_bytes = token.encode("utf-8")
    esperado_bytes = esperado.encode("utf-8") if esperado else b""
    if not esperado or not hmac.compare_digest(token_bytes, esperado_bytes):
        raise HTTPException(status_code=401, detail="Token de operador inválido.")
    return True


@router.post("/operador/login")
def login(dados: LoginRequest, request: Request):
    if not OPERATOR_USERNAME or not OPERATOR_PASSWORD:
        raise HTTPException(
            status_code=503,
            detail="Credenciais de operador não configuradas no ambiente.",
        )
    usuario_valido = hmac.compare_digest(
        dados.usuario.encode("utf-8"), OPERATOR_USERNAME.encode("utf-8")
    )
    senha_valida = hmac.compare_digest(
        dados.senha.encode("utf-8"), OPERATOR_PASSWORD.encode("utf-8")
    )
    if not (usuario_valido and senha_valida):
        raise HTTPException(status_code=401, detail="Credenciais inválidas.")
    token = getattr(request.app.state, "operator_token", None)
    if token is None:
        token = secrets.token_urlsafe(32)
        request.app.state.operator_token = token
    return {"access_token": token, "token_type": "bearer"}


@router.get("/produtos")
def listar_produtos(request: Request):
    return obter_service(request).listar_produtos()


@router.put("/operador/produtos/{produto_id}/preco")
def alterar_preco(
    produto_id: int,
    dados: PrecoRequest,
    request: Request,
    _: bool = Depends(operador_autenticado),
):
    return obter_service(request).alterar_preco(produto_id, dados.preco)


@router.get("/estoque")
def listar_estoque(request: Request):
    return obter_service(request).listar_estoque()


@router.get("/operador/estoque")
def listar_estoque_operador(request: Request, _: bool = Depends(operador_autenticado)):
    return obter_service(request).listar_estoque()


@router.post("/operador/estoque/{item_id}/reabastecer")
def reabastecer(
    item_id: int,
    dados: ReabastecimentoRequest,
    request: Request,
    _: bool = Depends(operador_autenticado),
):
    return obter_service(request).reabastecer(item_id, dados.quantidade)


@router.get("/credito")
def consultar_credito(request: Request):
    return obter_service(request).consultar_credito()


@router.post("/credito")
def inserir_credito(dados: CreditoRequest, request: Request):
    return obter_service(request).adicionar_credito(dados.denominacao)


@router.post("/credito/devolver")
def devolver_credito(request: Request):
    return obter_service(request).devolver_credito()


@router.post("/pedidos", status_code=201)
def criar_pedido(dados: PedidoRequest, request: Request):
    return obter_service(request).criar_pedido(
        dados.produto_id, dados.quantidade_acucar
    )


@router.get("/pedidos")
def listar_pedidos(request: Request):
    return obter_service(request).listar_pedidos()


@router.get("/pedidos/{pedido_id}")
def consultar_pedido(pedido_id: int, request: Request):
    return obter_service(request).consultar_pedido(pedido_id)


@router.post("/pedidos/{pedido_id}/cancelar")
def cancelar_pedido(pedido_id: int, request: Request):
    return obter_service(request).cancelar_pedido(pedido_id)


@router.get("/maquina")
def consultar_maquina(request: Request):
    return obter_service(request).consultar_maquina()


@router.post("/operador/manutencao/entrar")
def entrar_manutencao(request: Request, _: bool = Depends(operador_autenticado)):
    return obter_service(request).entrar_manutencao()


@router.post("/operador/manutencao/sair")
def sair_manutencao(request: Request, _: bool = Depends(operador_autenticado)):
    return obter_service(request).sair_manutencao()


@router.post("/operador/limpeza")
@router.post("/operador/manutencao/limpeza")
def registrar_limpeza(request: Request, _: bool = Depends(operador_autenticado)):
    return obter_service(request).registrar_limpeza()


@router.get("/operador/relatorio")
def relatorio(
    request: Request,
    inicio: date,
    fim: date,
    _: bool = Depends(operador_autenticado),
):
    return obter_service(request).relatorio_vendas(inicio, fim)


async def tratar_erro_validacao(_, erro: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(erro)})


async def tratar_erro_pydantic(_, erro: RequestValidationError):
    detalhes = [
        {
            chave: valor
            for chave, valor in erro_item.items()
            if chave not in {"input", "ctx"}
        }
        for erro_item in erro.errors()
    ]
    return JSONResponse(
        status_code=400,
        content={"detail": detalhes},
    )


async def tratar_erro_negocio(_, erro: ErroNegocio):
    status = 400
    if isinstance(
        erro,
        (
            MaquinaOcupada,
            PedidoNaoCancelavel,
            MaquinaForaDeManutencao,
            TransicaoInvalida,
            EstoqueInsuficiente,
        ),
    ):
        status = 409
    elif isinstance(erro, CreditoInsuficiente):
        status = 402
    elif isinstance(erro, CapacidadeExcedida):
        status = 422
    elif isinstance(erro, MaquinaIndisponivel):
        status = 503
    elif isinstance(erro, RecursoNaoEncontrado):
        status = 404
    return JSONResponse(
        status_code=status,
        content={"detail": erro.mensagem, "codigo": erro.codigo},
    )
