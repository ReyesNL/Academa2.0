from __future__ import annotations

import random
from dataclasses import dataclass, field

from modelos.academico import Carrera, CursoParalelo, Docente, Materia
from modelos.catalogo import CatalogoAcademico
from modelos.horario import Horario, SesionClase
from modelos.tiempo import Dia
from reglas.estrategias import DistribucionEquilibrada, EstrategiaDistribucion
from reglas.restricciones import ConjuntoRestricciones, Restriccion


class GeneracionFallida(Exception):
    pass


@dataclass(frozen=True)
class RequerimientoSesion:
    materia: Materia
    curso: CursoParalelo
    especialidad: str | None
    numero: int


@dataclass
class _Busqueda:
    requerimientos: list[RequerimientoSesion]
    contexto: list[SesionClase]
    orden_dias: dict[Dia, int]
    azar: random.Random | None
    obligatorias: Restriccion
    deseables: Restriccion
    estrategia: EstrategiaDistribucion
    asignadas: list[SesionClase] = field(default_factory=list)
    docente_de: dict[tuple[str, str], Docente] = field(default_factory=dict)
    pasos: int = 0

    def sesiones_del_par(self, clave: tuple[str, str]) -> int:
        return sum(1 for r in self.requerimientos if (r.curso.id, r.materia.id) == clave)

    def ubicadas_del_par(self, clave: tuple[str, str]) -> int:
        return sum(1 for s in self.asignadas if (s.curso.id, s.materia.id) == clave)


class GeneradorHorarios:
    # Inyección por constructor (catálogo, restricciones) y por propiedad (estrategia)
    def __init__(self, catalogo: CatalogoAcademico, restricciones: Restriccion,
                 estrategia: EstrategiaDistribucion | None = None, max_pasos: int = 200_000):
        self.catalogo = catalogo
        self.restricciones = restricciones
        self.estrategia = estrategia or DistribucionEquilibrada()
        self.max_pasos = max_pasos

    @property
    def estrategia(self) -> EstrategiaDistribucion:
        return self.__estrategia

    @estrategia.setter
    def estrategia(self, valor: EstrategiaDistribucion) -> None:
        if not isinstance(valor, EstrategiaDistribucion):
            raise TypeError("La estrategia debe ser una EstrategiaDistribucion")
        self.__estrategia = valor

    def generar_propuesta(self, carrera: Carrera, sesiones_ocupadas=(), semilla: int | None = None,
                          estrategia: EstrategiaDistribucion | None = None, version: int = 1) -> Horario:
        requerimientos = self._requerimientos(carrera)
        self._verificar_recursos(carrera, requerimientos)
        estrategia = estrategia or self.estrategia

        dias = list(Dia)
        azar = None
        if semilla is not None:
            azar = random.Random(semilla)
            azar.shuffle(dias)
        reglas = ConjuntoRestricciones("Reglas", self.restricciones.hojas())
        busqueda = _Busqueda(requerimientos, list(sesiones_ocupadas), {d: i for i, d in enumerate(dias)}, azar,
                             reglas.filtrar(lambda r: r.es_obligatoria), reglas.filtrar(lambda r: not r.es_obligatoria),
                             estrategia)

        if not self._asignar(busqueda, 0):
            raise GeneracionFallida(
                f"No existe una combinación que cumpla todas las restricciones para {carrera.nombre}. "
                "Revise la disponibilidad de docentes, aulas, laboratorios y tutorías.")

        sesiones = sorted(busqueda.asignadas,
                          key=lambda s: (s.curso.nivel, s.curso.nombre, s.franja.dia.orden, s.franja.hora_inicio))
        for numero, sesion in enumerate(sesiones, 1):
            sesion.id = numero
        return Horario(f"H-{carrera.id}-v{version}", carrera, sesiones, version=version, estrategia=estrategia.nombre)

    def _requerimientos(self, carrera: Carrera) -> list[RequerimientoSesion]:
        requerimientos = [
            RequerimientoSesion(materia, curso, especialidad, numero)
            for curso in carrera.paralelos
            for materia in carrera.materias_de_nivel(curso.nivel)
            for numero, especialidad in enumerate(materia.definir_requisitos_espacio(), 1)
        ]
        docentes = self.catalogo.docentes_de(carrera.facultad)

        # Se asignan primero las sesiones que requieren un espacio especializado.
        def dificultad(r: RequerimientoSesion):
            habilitados = sum(d.puede_dictar(r.materia) for d in docentes)
            return (r.especialidad is None, habilitados, r.materia.id, r.curso.nombre, r.numero)

        return sorted(requerimientos, key=dificultad)

    def _verificar_recursos(self, carrera: Carrera, requerimientos: list[RequerimientoSesion]) -> None:
        if not requerimientos:
            raise GeneracionFallida(f"{carrera.nombre} no tiene materias y paralelos del mismo nivel registrados.")
        if not self.catalogo.franjas:
            raise GeneracionFallida("No hay jornadas ni franjas horarias configuradas.")
        docentes = self.catalogo.docentes_de(carrera.facultad)
        aulas = self.catalogo.aulas_de(carrera.facultad)
        for r in requerimientos:
            if not any(d.puede_dictar(r.materia) for d in docentes):
                raise GeneracionFallida(f"Ningún docente de {carrera.facultad.nombre} está habilitado para "
                                        f"{r.materia.nombre} de {carrera.nombre}.")
            if not any(a.cumple_requisitos(r.curso.numero_estudiantes, r.especialidad) for a in aulas):
                espacio = f"laboratorio de {r.especialidad}" if r.especialidad else "aula"
                raise GeneracionFallida(f"No hay un {espacio} con capacidad para {r.curso.numero_estudiantes} "
                                        f"estudiantes en {carrera.facultad.nombre} ({r.materia.nombre}).")

    def _asignar(self, b: _Busqueda, indice: int) -> bool:
        if indice == len(b.requerimientos):
            return True
        req = b.requerimientos[indice]
        clave = (req.curso.id, req.materia.id)
        for candidata in self._candidatas(b, req):
            b.pasos += 1
            if b.pasos > self.max_pasos:
                raise GeneracionFallida("La búsqueda tardó demasiado. Revise que las restricciones no sean "
                                        "imposibles de cumplir.")
            docente_nuevo = clave not in b.docente_de
            if docente_nuevo and not self._alcanza_la_carga(b, candidata, clave):
                continue
            if b.obligatorias.validar(candidata, b.contexto):
                continue
            if docente_nuevo:
                b.docente_de[clave] = candidata.docente
            b.asignadas.append(candidata)
            b.contexto.append(candidata)
            if self._asignar(b, indice + 1):
                return True
            # Retroceso (backtracking): se deshace la opción y se prueba la siguiente
            b.asignadas.pop()
            b.contexto.pop()
            if docente_nuevo:
                del b.docente_de[clave]
        return False

    # Antes de elegir un docente se comprueba que le alcancen las horas para todas las sesiones de la materia
    @staticmethod
    def _alcanza_la_carga(b: _Busqueda, candidata: SesionClase, clave: tuple[str, str]) -> bool:
        docente, horas = candidata.docente, candidata.franja.duracion_horas
        comprometidas = sum(b.sesiones_del_par(par) - b.ubicadas_del_par(par)
                            for par, d in b.docente_de.items() if d == docente)
        total = docente.calcular_carga_horaria(b.contexto) + (comprometidas + b.sesiones_del_par(clave)) * horas
        return total <= docente.carga_horaria_maxima

    def _candidatas(self, b: _Busqueda, req: RequerimientoSesion) -> list[SesionClase]:
        facultad = req.curso.carrera.facultad
        clave = (req.curso.id, req.materia.id)
        if clave in b.docente_de:
            docentes = [b.docente_de[clave]]
        else:
            docentes = [d for d in self.catalogo.docentes_de(facultad) if d.puede_dictar(req.materia)]
            if b.azar:
                b.azar.shuffle(docentes)
            docentes.sort(key=lambda d: d.calcular_carga_horaria(b.contexto))
        aulas = sorted((a for a in self.catalogo.aulas_de(facultad)
                        if a.cumple_requisitos(req.curso.numero_estudiantes, req.especialidad)),
                       key=lambda a: a.capacidad)
        candidatas = [SesionClase(0, req.materia, docente, req.curso, aula, franja, req.especialidad)
                      for franja in self.catalogo.franjas
                      for docente in docentes
                      for aula in aulas]
        candidatas.sort(key=lambda s: self._preferencia(b, s))
        return candidatas

    def _preferencia(self, b: _Busqueda, sesion: SesionClase) -> tuple:
        deseable_incumplida = b.deseables.validar(sesion, b.asignadas) is not None
        return (deseable_incumplida, *b.estrategia.puntuar(sesion, b.asignadas, b.orden_dias))
