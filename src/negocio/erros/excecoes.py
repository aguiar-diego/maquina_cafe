"""Exceções de negócio.

Não conhecem HTTP. O tratador de erros em endpoints/ converte o atributo
`codigo` no status HTTP correspondente.
"""


class ErroNegocio(Exception):
    codigo = "ERRO_NEGOCIO"
    mensagem_padrao = "Erro de negócio."

    def __init__(self, mensagem: str | None = None):
        self.mensagem = mensagem or self.mensagem_padrao
        super().__init__(self.mensagem)


class MaquinaOcupada(ErroNegocio):  # 409
    codigo = "MAQUINA_OCUPADA"
    mensagem_padrao = "A máquina está preparando outra bebida."


class MaquinaIndisponivel(ErroNegocio):  # 503
    codigo = "MAQUINA_INDISPONIVEL"
    mensagem_padrao = "A máquina está indisponível para pedidos."


class PedidoNaoCancelavel(ErroNegocio):  # 409
    codigo = "PEDIDO_NAO_CANCELAVEL"
    mensagem_padrao = "Só é possível cancelar um pedido em preparo."


class TransicaoInvalida(ErroNegocio):  # 409
    codigo = "TRANSICAO_INVALIDA"
    mensagem_padrao = "Operação não permitida no estado atual da máquina."


class MaquinaForaDeManutencao(ErroNegocio):  # 409
    codigo = "FORA_DE_MANUTENCAO"
    mensagem_padrao = "Esta operação só é permitida em modo de manutenção."


class RecursoNaoEncontrado(ErroNegocio):
    codigo = "NAO_ENCONTRADO"
    mensagem_padrao = "O recurso solicitado não foi encontrado."


class CreditoInsuficiente(ErroNegocio):
    codigo = "CREDITO_INSUFICIENTE"
    mensagem_padrao = "Crédito insuficiente para este produto."


class EstoqueInsuficiente(ErroNegocio):  # 409
    codigo = "ESTOQUE_INSUFICIENTE"
    mensagem_padrao = "Estoque ou copo insuficiente para preparar a bebida."


class CapacidadeExcedida(ErroNegocio):  # 422
    codigo = "CAPACIDADE_EXCEDIDA"
    mensagem_padrao = "A quantidade excede a capacidade máxima do reservatório."
