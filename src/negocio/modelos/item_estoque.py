from dataclasses import dataclass


@dataclass
class ItemEstoque:
    id: int
    nome: str
    quantidade: int
    alerta: bool
    unidade: str
    capacidade_maxima: int
    limite_alerta: int
