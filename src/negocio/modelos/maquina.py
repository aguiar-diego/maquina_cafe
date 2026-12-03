from dataclasses import dataclass

from negocio.estados.estado import EstadoMaquina

@dataclass
class Maquina:
    credito: float
    estado: EstadoMaquina
    preparos_desde_limpeza: int