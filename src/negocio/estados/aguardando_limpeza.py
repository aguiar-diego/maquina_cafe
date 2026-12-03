from ..erros import MaquinaIndisponivel

from .estado import EstadoMaquina


class AguardandoLimpeza(EstadoMaquina):
    nome = "AGUARDANDO_LIMPEZA"

    def criar_pedido(self) -> None:
        raise MaquinaIndisponivel(
            "A máquina aguarda limpeza. Chame o operador."
        )  # 503

    def entrar_manutencao(self) -> str:
        return "MANUTENCAO"