from __future__ import annotations

from abc import abstractmethod
from enum import Enum
from typing import TYPE_CHECKING

from modelos.base import Entidad

if TYPE_CHECKING:
    from modelos.academico import CursoParalelo, Docente
    from modelos.horario import SesionClase
    from modelos.tiempo import FranjaHoraria


class TipoActividad(Enum):
    TUTORIA = "Tutoría"
    INVESTIGACION = "Investigación"
    VINCULACION = "Vinculación"
    GESTION = "Gestión"


# Clase abstracta: tutorías y actividades institucionales heredan de aquí
class ActividadDocente(Entidad):
    def __init__(self, id: str, docente: Docente, franja: FranjaHoraria, descripcion: str = ""):
        super().__init__(id, descripcion.strip() or self.tipo.value)
        self.docente = docente
        self.franja = franja

    @property
    @abstractmethod
    def tipo(self) -> TipoActividad: ...

    @property
    def descripcion(self) -> str:
        return self.nombre

    @property
    def horas(self) -> int:
        return self.franja.duracion_horas

    def verificar_compatibilidad(self, sesion: SesionClase) -> bool:
        return not (sesion.franja == self.franja and sesion.docente == self.docente)

    def describir(self) -> str:
        return f"{self.tipo.value} de {self.docente.nombre} el {self.franja}"


class Tutoria(ActividadDocente):
    def __init__(self, id: str, docente: Docente, franja: FranjaHoraria, curso: CursoParalelo,
                 descripcion: str = ""):
        super().__init__(id, docente, franja, descripcion)
        self.curso = curso

    @property
    def tipo(self) -> TipoActividad:
        return TipoActividad.TUTORIA

    # Polimorfismo + super(): además del docente, la tutoría ocupa a los estudiantes del paralelo
    def verificar_compatibilidad(self, sesion: SesionClase) -> bool:
        choca_con_paralelo = sesion.franja == self.franja and sesion.curso == self.curso
        return super().verificar_compatibilidad(sesion) and not choca_con_paralelo

    def describir(self) -> str:
        return f"{super().describir()} con el paralelo {self.curso.nombre} de {self.curso.carrera.nombre}"


class ActividadInstitucional(ActividadDocente):
    def __init__(self, id: str, docente: Docente, franja: FranjaHoraria, tipo: TipoActividad,
                 descripcion: str = ""):
        if tipo is TipoActividad.TUTORIA:
            raise ValueError("Las tutorías se registran con la clase Tutoria")
        self.__tipo = tipo
        super().__init__(id, docente, franja, descripcion)

    @property
    def tipo(self) -> TipoActividad:
        return self.__tipo
