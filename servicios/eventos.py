from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modelos.academico import Carrera


class TipoEvento(Enum):
    GENERADO = "Propuesta generada"
    MODIFICADO = "Asignación modificada"
    ENVIADO = "Enviado a aprobación"
    APROBADO = "Horario aprobado"
    RECHAZADO = "Horario rechazado"
    NUEVA_VERSION = "Nueva versión"
    DESCARTADO = "Propuesta descartada"


# Evento inmutable que el gestor envía a los observadores
@dataclass(frozen=True)
class Evento:
    tipo: TipoEvento
    carrera: Carrera
    usuario: str
    detalle: str = ""
    fecha: datetime = field(default_factory=datetime.now)

    @property
    def mensaje(self) -> str:
        texto = f"{self.tipo.value} · {self.carrera.nombre}"
        return f"{texto}: {self.detalle}" if self.detalle else texto


# Patrón Observer: el notificador avisa a sus suscriptores sin conocer sus clases concretas
class Observador(ABC):
    @abstractmethod
    def actualizar(self, evento: Evento) -> None: ...


class Notificador:
    def __init__(self):
        self.__observadores: list[Observador] = []

    def suscribir(self, observador: Observador) -> None:
        if observador not in self.__observadores:
            self.__observadores.append(observador)

    def desuscribir(self, observador: Observador) -> None:
        self.__observadores.remove(observador)

    def notificar(self, evento: Evento) -> None:
        for observador in list(self.__observadores):
            observador.actualizar(evento)
