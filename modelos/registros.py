from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


# Cada registro guarda quién hizo qué y cuándo
@dataclass
class RegistroBitacora:
    fecha: datetime
    tipo: str
    carrera_id: str
    usuario: str
    detalle: str


@dataclass
class Notificacion:
    id: int
    usuario_id: str
    fecha: datetime
    mensaje: str
    leida: bool = False
