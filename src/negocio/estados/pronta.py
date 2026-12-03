from .estado import EstadoMaquina
 
 
class Pronta(EstadoMaquina):
    nome = "PRONTA"
 
    def criar_pedido(self) -> None:
        pass  # permitido
 
    def entrar_manutencao(self) -> str:
        return "MANUTENCAO"
 