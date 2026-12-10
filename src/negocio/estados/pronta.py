from .estado import EstadoMaquina


class Pronta(EstadoMaquina):
    def criar_pedido(self) -> None:
        return

    def entrar_manutencao(self) -> str:
        return "MANUTENCAO"
 