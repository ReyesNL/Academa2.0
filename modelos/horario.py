from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass, field, replace
from datetime import datetime
from functools import singledispatchmethod
from typing import TYPE_CHECKING, Iterable

from modelos.base import Consultable, Prototipo
from modelos.estados import EstadoBorrador, EstadoHorario
from modelos.tiempo import Dia, FranjaHoraria

if TYPE_CHECKING:
    from modelos.academico import Carrera, CursoParalelo, Docente, Materia
    from modelos.espacios import Aula


@dataclass(eq=False)
class SesionClase(Prototipo):
    id: int
    materia: Materia
    docente: Docente
    curso: CursoParalelo
    aula: Aula
    franja: FranjaHoraria
    especialidad_requerida: str | None = None

    @property
    def requiere_laboratorio(self) -> bool:
        return self.especialidad_requerida is not None

    def reasignar(self, franja: FranjaHoraria, aula: Aula, docente: Docente) -> None:
        self.franja, self.aula, self.docente = franja, aula, docente

    def clonar(self) -> SesionClase:
        return replace(self)

    def validar_asignacion(self, restricciones, sesiones: list[SesionClase]) -> list[str]:
        return [problema for r in restricciones if (problema := r.validar(self, sesiones))]

    def __str__(self) -> str:
        return (f"{self.materia.nombre} | Paralelo {self.curso.nombre} | {self.docente.nombre} | "
                f"{self.aula.nombre} | {self.franja}")


@dataclass
class Conflicto:
    id: int
    tipo: str
    descripcion: str
    prioridad: int
    sesiones_involucradas: list[SesionClase] = field(default_factory=list)

    @property
    def es_grave(self) -> bool:
        return self.prioridad == 1

    def describir(self) -> str:
        return f"[{'ERROR' if self.es_grave else 'AVISO'}] {self.tipo}: {self.descripcion}"


class Horario(Collection, Prototipo):
    def __init__(self, id: str, carrera: Carrera, sesiones: Iterable[SesionClase] = (),
                 fecha_generacion: datetime | None = None, version: int = 1, estrategia: str = ""):
        self.id = id
        self.carrera = carrera
        self.fecha_generacion = fecha_generacion or datetime.now()
        self.estrategia = estrategia
        self.__version = version
        self.__sesiones = list(sesiones)
        self.__estado: EstadoHorario = EstadoBorrador()
        self.__revisado_por: str | None = None
        self.__fecha_revision: datetime | None = None
        self.__observacion = ""

    @classmethod
    def reconstruir(cls, id: str, carrera: Carrera, sesiones: Iterable[SesionClase], fecha_generacion: datetime,
                    version: int, estado: EstadoHorario, estrategia: str = "", revisado_por: str | None = None,
                    fecha_revision: datetime | None = None, observacion: str = "") -> Horario:
        horario = cls(id, carrera, sesiones, fecha_generacion, version, estrategia)
        horario.__estado = estado
        horario.__revisado_por = revisado_por
        horario.__fecha_revision = fecha_revision
        horario.__observacion = observacion
        return horario

    def __iter__(self):
        return iter(self.__sesiones)

    def __len__(self) -> int:
        return len(self.__sesiones)

    def __contains__(self, sesion) -> bool:
        return sesion in self.__sesiones

    @property
    def estado(self) -> EstadoHorario:
        return self.__estado

    @property
    def version(self) -> int:
        return self.__version

    @property
    def revisado_por(self) -> str | None:
        return self.__revisado_por

    @property
    def fecha_revision(self) -> datetime | None:
        return self.__fecha_revision

    @property
    def observacion(self) -> str:
        return self.__observacion

    @property
    def editable(self) -> bool:
        return self.__estado.permite_edicion

    @property
    def horas_totales(self) -> int:
        return sum(s.franja.duracion_horas for s in self.__sesiones)

    def describir_estado(self) -> str:
        return self.__estado.describir(self)

    def buscar_sesion(self, id: int) -> SesionClase:
        for sesion in self.__sesiones:
            if sesion.id == id:
                return sesion
        raise KeyError(f"El horario no tiene la sesión {id}")

    # Sobrecarga de métodos: el mismo nombre responde según el tipo del argumento
    @singledispatchmethod
    def sesiones_de(self, criterio) -> list[SesionClase]:
        raise TypeError(f"No se puede filtrar el horario por {type(criterio).__name__}")

    @sesiones_de.register(Consultable)
    def _(self, criterio: Consultable) -> list[SesionClase]:
        return criterio.consultar_horario(self)

    @sesiones_de.register(Dia)
    def _(self, criterio: Dia) -> list[SesionClase]:
        return [s for s in self.__sesiones if s.franja.dia is criterio]

    @sesiones_de.register(FranjaHoraria)
    def _(self, criterio: FranjaHoraria) -> list[SesionClase]:
        return [s for s in self.__sesiones if s.franja == criterio]

    def registrar_edicion(self) -> None:
        self.__estado = self.__estado.editar(self)

    def agregar_sesion(self, sesion: SesionClase) -> None:
        self.registrar_edicion()
        self.__sesiones.append(sesion)

    def eliminar_sesion(self, sesion: SesionClase) -> None:
        self.registrar_edicion()
        self.__sesiones.remove(sesion)

    def enviar_a_revision(self) -> None:
        self.__estado = self.__estado.enviar(self)
        self.__revisado_por, self.__fecha_revision, self.__observacion = None, None, ""

    def aprobar(self, revisor: str, observacion: str = "") -> None:
        self.__estado = self.__estado.aprobar(self)
        self.__registrar_revision(revisor, observacion)

    def rechazar(self, revisor: str, observacion: str) -> None:
        if not observacion.strip():
            raise ValueError("Indique el motivo del rechazo para que el administrador pueda corregirlo")
        self.__estado = self.__estado.rechazar(self)
        self.__registrar_revision(revisor, observacion)

    def __registrar_revision(self, revisor: str, observacion: str) -> None:
        self.__revisado_por = revisor
        self.__fecha_revision = datetime.now()
        self.__observacion = observacion.strip()

    # Patrón Prototype: la nueva versión parte de una copia del horario actual
    def clonar(self) -> Horario:
        return Horario(f"H-{self.carrera.id}-v{self.__version + 1}", self.carrera,
                       [s.clonar() for s in self.__sesiones], datetime.now(), self.__version + 1, self.estrategia)
