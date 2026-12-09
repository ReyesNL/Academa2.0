from __future__ import annotations

from modelos.academico import Carrera, CursoParalelo, Docente, Facultad, Materia
from modelos.actividades import ActividadDocente
from modelos.espacios import Aula
from modelos.tiempo import FranjaHoraria, JornadaAcademica


class CatalogoAcademico:
    def __init__(self):
        self.facultades: list[Facultad] = []
        self.docentes: list[Docente] = []
        self.aulas: list[Aula] = []
        self.jornadas: list[JornadaAcademica] = []

    def agregar_facultad(self, facultad: Facultad) -> Facultad:
        self.facultades.append(facultad)
        return facultad

    def agregar_docente(self, docente: Docente) -> Docente:
        self.docentes.append(docente)
        return docente

    def agregar_aula(self, aula: Aula) -> Aula:
        self.aulas.append(aula)
        return aula

    def agregar_jornada(self, jornada: JornadaAcademica) -> JornadaAcademica:
        if any(jornada.se_superpone(j) for j in self.jornadas if j is not jornada):
            raise ValueError(f"La jornada {jornada.nombre} se cruza con otra jornada registrada")
        self.jornadas.append(jornada)
        return jornada

    @property
    def carreras(self) -> list[Carrera]:
        return [c for f in self.facultades for c in f.listar_carreras()]

    @property
    def materias(self) -> list[Materia]:
        return [m for c in self.carreras for m in c.materias]

    @property
    def paralelos(self) -> list[CursoParalelo]:
        return [p for c in self.carreras for p in c.paralelos]

    @property
    def actividades(self) -> list[ActividadDocente]:
        return [a for d in self.docentes for a in d.actividades]

    @property
    def franjas(self) -> list[FranjaHoraria]:
        return sorted(f for j in self.jornadas for f in j.franjas)

    def docentes_de(self, facultad: Facultad) -> list[Docente]:
        return [d for d in self.docentes if d.facultad == facultad]

    def aulas_de(self, facultad: Facultad) -> list[Aula]:
        return [a for a in self.aulas if a.facultad == facultad]

    def materias_de(self, facultad: Facultad) -> list[Materia]:
        return [m for c in facultad.listar_carreras() for m in c.materias]

    def actividades_en(self, franja: FranjaHoraria) -> list[ActividadDocente]:
        return [a for a in self.actividades if a.franja == franja]

    def facultad(self, id: str) -> Facultad | None:
        return _buscar(self.facultades, id)

    def carrera(self, id: str) -> Carrera | None:
        return _buscar(self.carreras, id)

    def materia(self, id: str) -> Materia | None:
        return _buscar(self.materias, id)

    def curso(self, id: str) -> CursoParalelo | None:
        return _buscar(self.paralelos, id)

    def docente(self, id: str) -> Docente | None:
        return _buscar(self.docentes, id)

    def aula(self, id: str) -> Aula | None:
        return _buscar(self.aulas, id)

    def jornada(self, id: str) -> JornadaAcademica | None:
        return _buscar(self.jornadas, id)

    def franja(self, id: str) -> FranjaHoraria | None:
        return _buscar(self.franjas, id)

    def actividad(self, id: str) -> ActividadDocente | None:
        return _buscar(self.actividades, id)


# Búsqueda por id que reutilizan todas las consultas del catálogo
def _buscar(coleccion, id):
    return next((x for x in coleccion if x.id == id), None)
