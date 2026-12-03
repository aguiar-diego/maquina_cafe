from .estado import EstadoMaquina
from .pronta import Pronta
from .preparando import Preparando
from .aguardando_limpeza import AguardandoLimpeza
from .manutencao import Manutencao

_ESTADOS = {
    "PRONTA": Pronta,
    "PREPARANDO": Preparando,
    "AGUARDANDO_LIMPEZA": AguardandoLimpeza,
    "MANUTENCAO": Manutencao,
}

__all__ = [
    "EstadoMaquina",
    "Pronta",
    "Preparando",
    "AguardandoLimpeza",
    "Manutencao",
    "carregar_estado",
]


def carregar_estado(nome: str) -> EstadoMaquina:
    """Converte o texto salvo no banco no objeto de estado correspondente."""
    try:
        return _ESTADOS[nome]()
    except KeyError:
        raise ValueError(f"Estado desconhecido: {nome}")