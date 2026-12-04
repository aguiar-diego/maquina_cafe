from .estado import EstadoMaquina


class Pronta(EstadoMaquina):
    nome = "PRONTA"

    def criar_pedido(self) -> None:
        return

    def entrar_manutencao(self) -> str:
        return "MANUTENCAO"
 