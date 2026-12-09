from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from modelos.base import Consultable, Entidad
from modelos.disponibilidad import Disponibilidad

if TYPE_CHECKING:
    from modelos.academico import Facultad
    from modelos.horario import SesionClase
    from modelos.tiempo import FranjaHoraria


class Aula(Entidad, Consultable):
    def __init__(self, id: str, nombre: str, capacidad: int, facultad: Facultad,
                 caracteristicas: Iterable[str] = ()):
        super().__init__(id, nombre)
        self.facultad = facultad
        self.capacidad = capacidad
        self.caracteristicas = list(caracteristicas)
        self.disponibilidad = Disponibilidad()

    @property
    def capacidad(self) -> int:
        return self.__capacidad

    @capacidad.setter
    def capacidad(self, valor: int) -> None:
        if not 1 <= int(valor) <= 300:
            raise ValueError("La capacidad debe estar entre 1 y 300 estudiantes")
        self.__capacidad = int(valor)

    @property
    def tipo(self) -> str:
        return "Aula"

    @property
    def es_laboratorio(self) -> bool:
        return False

    @property
    def especialidad(self) -> str | None:
        return None

    def registrar_disponibilidad(self, franja: FranjaHoraria, disponible: bool) -> None:
        self.disponibilidad.registrar(franja, disponible)

    def verificar_disponibilidad(self, franja: FranjaHoraria) -> bool:
        return self.disponibilidad.esta_disponible(franja)

    # Polimorfismo: el laboratorio redefine este método
    def cumple_requisitos(self, numero_estudiantes: int, especialidad: str | None) -> bool:
        return especialidad is None and numero_estudiantes <= self.capacidad

    def participa_en(self, sesion: SesionClase) -> bool:
        return sesion.aula == self

    def describir(self) -> str:
        return f"{self.tipo} · capacidad {self.capacidad} · {', '.join(self.caracteristicas) or 'sin extras'}"


# Herencia: un laboratorio es un aula con especialidad y equipamiento
class Laboratorio(Aula):
    def __init__(self, id: str, nombre: str, capacidad: int, facultad: Facultad,
                 especialidad: str, equipamiento: Iterable[str] = ()):
        super().__init__(id, nombre, capacidad, facultad)
        self.__especialidad = self._validar_texto(especialidad, "especialidad")
        self.equipamiento = list(equipamiento)

    @property
    def tipo(self) -> str:
        return f"Laboratorio de {self.especialidad}"

    @property
    def es_laboratorio(self) -> bool:
        return True

    @property
    def especialidad(self) -> str:
        return self.__especialidad

    def verificar_equipamiento_requerido(self, especialidad: str | None) -> bool:
        return especialidad == self.especialidad

    def cumple_requisitos(self, numero_estudiantes: int, especialidad: str | None) -> bool:
        return self.verificar_equipamiento_requerido(especialidad) and numero_estudiantes <= self.capacidad

    def describir(self) -> str:
        return f"{self.tipo} · capacidad {self.capacidad} · {', '.join(self.equipamiento) or 'sin equipamiento'}"
