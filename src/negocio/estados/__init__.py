from .aguardando_limpeza import AguardandoLimpeza
from .estado import EstadoMaquina
from .manutencao import Manutencao
from .preparando import Preparando
from .pronta import Pronta

_ESTADOS = {
    "PRONTA": Pronta,
    "PREPARANDO": Preparando,
    "AGUARDANDO_LIMPEZA": AguardandoLimpeza,
    "MANUTENCAO": Manutencao,
}

__all__ = [
    "AguardandoLimpeza",
    "EstadoMaquina",
    "Manutencao",
    "Preparando",
    "Pronta",
    "carregar_estado",
]


def carregar_estado(nome: str) -> EstadoMaquina:
    """Converte o texto salvo no banco no objeto de estado correspondente."""
    try:
        return _ESTADOS[nome]()
    except KeyError:
        raise ValueError(f"Estado desconhecido: {nome}")
