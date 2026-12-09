from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modelos.horario import SesionClase
    from modelos.tiempo import Dia


# Patrón Strategy: distintas formas de repartir las clases en la semana
class EstrategiaDistribucion(ABC):
    nombre = ""
    descripcion = ""

    @abstractmethod
    def puntuar(self, sesion: SesionClase, asignadas: list[SesionClase], orden_dias: dict[Dia, int]) -> tuple: ...

    @staticmethod
    def clases_del_dia(sesion: SesionClase, asignadas: list[SesionClase]) -> int:
        return sum(1 for s in asignadas if s.curso == sesion.curso and s.franja.dia is sesion.franja.dia)

    def __str__(self) -> str:
        return self.nombre


class DistribucionEquilibrada(EstrategiaDistribucion):
    nombre = "Equilibrada"
    descripcion = "Reparte las clases en toda la semana, con pocas clases por día."

    def puntuar(self, sesion, asignadas, orden_dias):
        return (self.clases_del_dia(sesion, asignadas), sesion.franja.hora_inicio, orden_dias[sesion.franja.dia])


class DistribucionCompacta(EstrategiaDistribucion):
    nombre = "Compacta"
    descripcion = "Agrupa las clases en menos días para dejar días libres."

    def puntuar(self, sesion, asignadas, orden_dias):
        clases = self.clases_del_dia(sesion, asignadas)
        preferencia = 0 if 0 < clases < 4 else (1 if clases == 0 else 2)
        return (preferencia, orden_dias[sesion.franja.dia], sesion.franja.hora_inicio)


class DistribucionMatutina(EstrategiaDistribucion):
    nombre = "Prioriza mañanas"
    descripcion = "Ubica primero las clases en las horas más tempranas."

    def puntuar(self, sesion, asignadas, orden_dias):
        return (sesion.franja.hora_inicio, self.clases_del_dia(sesion, asignadas), orden_dias[sesion.franja.dia])


ESTRATEGIAS: tuple[EstrategiaDistribucion, ...] = (DistribucionEquilibrada(), DistribucionCompacta(),
                                                   DistribucionMatutina())


# Si no se encuentra el nombre se usa la distribución equilibrada
def buscar_estrategia(nombre: str | None) -> EstrategiaDistribucion:
    return next((e for e in ESTRATEGIAS if e.nombre == nombre), ESTRATEGIAS[0])
