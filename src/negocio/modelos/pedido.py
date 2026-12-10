from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

try:
    from .bebida import Bebida
    from .status_pedido_enum import StatusPedido
except ImportError:
    from negocio.modelos.bebida import Bebida
    from negocio.modelos.status_pedido_enum import StatusPedido


@dataclass
class Pedido:
    id: int
    bebida: Bebida
    quantidade_acucar: int
    preco: Decimal
    status: StatusPedido
    data_hora: datetime
    previsao_termino: datetime | None
