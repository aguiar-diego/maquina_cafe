from ..erros import MaquinaIndisponivel, TransicaoInvalida

from .estado import EstadoMaquina


class Manutencao(EstadoMaquina):
    nome = "MANUTENCAO"

    def criar_pedido(self) -> None:
        raise MaquinaIndisponivel("A máquina está em manutenção.")  # 503

    def entrar_manutencao(self) -> str:
        raise TransicaoInvalida("A máquina já está em manutenção.")

    def sair_manutencao(self, limpeza_pendente: bool) -> str:
        # RN08: volta a PRONTA, ou AGUARDANDO_LIMPEZA se a limpeza ainda está pendente
        return "AGUARDANDO_LIMPEZA" if limpeza_pendente else "PRONTA"

    def reabastecer(self) -> None:
        pass  # permitido (RN09)

    def registrar_limpeza(self) -> None:
        pass  # permitido (RN07)