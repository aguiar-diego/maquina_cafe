from decimal import Decimal, InvalidOperation

from persistencia.repositorios.cardapio_repository import CardapioRepository


class CardapioService:

    def __init__(self, repository: CardapioRepository):
        self.repository = repository

    def listar_bebidas(self):
        return self.repository.listar_bebidas()

    def buscar_por_id(self, bebida_id: int):
        bebida = self.repository.buscar_por_id(bebida_id)

        if bebida is None:
            raise LookupError("Bebida não encontrada.")

        return bebida

    def alterar_preco(self, bebida_id: int, novo_preco):
        try:
            preco = Decimal(str(novo_preco))
        except (InvalidOperation, ValueError):
            raise ValueError("Preço inválido.")

        if not preco.is_finite() or preco <= 0:
            raise ValueError("O preço deve ser maior que zero.")

        # Verifica se a bebida existe
        self.buscar_por_id(bebida_id)

        # Atualiza o preço no banco
        self.repository.atualizar_preco(bebida_id, preco)

        return self.buscar_por_id(bebida_id)