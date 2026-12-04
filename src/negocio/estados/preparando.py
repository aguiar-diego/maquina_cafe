from ..erros import MaquinaOcupada, TransicaoInvalida

from .estado import EstadoMaquina


class Preparando(EstadoMaquina):
    nome = "PREPARANDO"

    def criar_pedido(self) -> None:
        raise MaquinaOcupada()  # 409

    def cancelar_pedido(self) -> None:
        return

    def entrar_manutencao(self) -> str:
        raise TransicaoInvalida(
            "Não é possível entrar em manutenção durante um preparo."
        )