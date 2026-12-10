from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Bebida:
    id: int
    nome: str
    preco: Decimal
    tempo_preparo_s: int
    agua_ml: int
    cafe_g: int
    leite_ml: int
    chocolate_g: int
