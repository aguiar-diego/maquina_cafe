from ..erros import (
    MaquinaForaDeManutencao,
    MaquinaOcupada,
    PedidoNaoCancelavel,
    TransicaoInvalida,
)


class EstadoMaquina:
    nome = "BASE"

    # RN02: criação de pedido
    def criar_pedido(self) -> None:
        raise MaquinaOcupada()

    # RN05: cancelamento
    def cancelar_pedido(self) -> None:
        raise PedidoNaoCancelavel()

    # RN08: manutenção
    def entrar_manutencao(self) -> str:
        raise TransicaoInvalida()

    def sair_manutencao(self, limpeza_pendente: bool) -> str:
        del limpeza_pendente
        raise TransicaoInvalida("A máquina não está em manutenção.")

    # RN09: reabastecimento
    def reabastecer(self) -> None:
        raise MaquinaForaDeManutencao()

    # RN07: limpeza
    def registrar_limpeza(self) -> None:
        raise MaquinaForaDeManutencao()