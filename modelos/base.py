from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modelos.horario import Horario, SesionClase


class Entidad(ABC):
    def __init__(self, id: str, nombre: str):
        self.__id = self._validar_texto(id, "id")
        self.nombre = nombre

    @property
    def id(self) -> str:
        return self.__id

    @property
    def nombre(self) -> str:
        return self._nombre

    @nombre.setter
    def nombre(self, valor: str) -> None:
        self._nombre = self._validar_texto(valor, "nombre")

    @staticmethod
    def _validar_texto(valor, campo: str) -> str:
        texto = str(valor).strip()
        if not texto:
            raise ValueError(f"El campo «{campo}» no puede estar vacío")
        return texto

    @abstractmethod
    def describir(self) -> str: ...

    # Sobrecarga de operadores: dos entidades son iguales si son del mismo tipo y tienen el mismo id
    def __eq__(self, otro) -> bool:
        return type(self) is type(otro) and self.id == otro.id

    def __hash__(self) -> int:
        return hash((type(self).__name__, self.id))

    def __str__(self) -> str:
        return self.nombre

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self.id!r}, nombre={self.nombre!r})"


# Interfaz: docentes, aulas, materias y paralelos se pueden consultar en un horario
class Consultable(ABC):
    @abstractmethod
    def participa_en(self, sesion: SesionClase) -> bool: ...

    def consultar_horario(self, horario: Horario) -> list[SesionClase]:
        return [s for s in horario if self.participa_en(s)]


class Prototipo(ABC):
    @abstractmethod
    def clonar(self): ...
