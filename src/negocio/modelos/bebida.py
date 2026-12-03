from dataclasses import dataclass

@dataclass
class Bebida:
    id: int
    nome: str
    preco: float
    tempo_preparo_s: int
    agua_ml: int
    cafe_g: int
    leite_ml: int
    chocolate_g: int