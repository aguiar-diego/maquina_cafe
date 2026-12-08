import pytest

import suporte
from suporte import Maquina

APP = suporte.preparar_ambiente()


@pytest.fixture
def m():
    """Máquina nova (banco recriado, API reiniciada) para CADA teste."""
    maquina = Maquina(APP)
    yield maquina
    maquina.fechar()
