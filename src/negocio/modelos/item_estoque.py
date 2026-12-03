from dataclasses import dataclass

@dataclass
class ItemEstoque:
    id: int
    nome: str
    quantidade: int
    unidade: str
    capacidade_maxima: int
    limite_alerta: int