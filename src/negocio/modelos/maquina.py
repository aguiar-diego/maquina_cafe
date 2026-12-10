from dataclasses import dataclass
from decimal import Decimal

try:
    from ..estados.estado import EstadoMaquina
except ImportError:
    from negocio.estados.estado import EstadoMaquina


@dataclass
class Maquina:
    credito: Decimal
    estado: EstadoMaquina
    preparos_desde_limpeza: int
