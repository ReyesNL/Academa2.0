from __future__ import annotations

from typing import Iterable

from modelos.academico import Carrera
from modelos.tiempo import FranjaHoraria
from reglas.restricciones import ConjuntoRestricciones, Restriccion, RestriccionFranjaBloqueada
from repositorios.interfaces import RepositorioRestricciones


class ServicioRestricciones:
    def __init__(self, reglas: ConjuntoRestricciones, repositorio: RepositorioRestricciones,
                 especificas: ConjuntoRestricciones | None = None):
        self.reglas = reglas
        self.repositorio = repositorio
        self.especificas = especificas if especificas is not None else reglas

    def listar(self) -> list[Restriccion]:
        return self.reglas.hojas()

    def _guardar(self) -> None:
        self.repositorio.guardar(self.reglas.hojas())

    def alternar_activa(self, restriccion: Restriccion) -> None:
        restriccion.activa = not restriccion.activa
        self._guardar()

    def cambiar_prioridad(self, restriccion: Restriccion) -> None:
        restriccion.prioridad = 2 if restriccion.es_obligatoria else 1
        self._guardar()

    # Los bloqueos nuevos van al grupo de restricciones de carrera
    def agregar_bloqueo(self, carrera: Carrera, franjas: Iterable[FranjaHoraria], motivo: str,
                        prioridad: int = 1) -> RestriccionFranjaBloqueada:
        bloqueo = RestriccionFranjaBloqueada(self.reglas.siguiente_id(), carrera.id, [f.id for f in franjas], motivo,
                                             prioridad)
        self.especificas.agregar(bloqueo)
        self._guardar()
        return bloqueo

    def editar_bloqueo(self, bloqueo: RestriccionFranjaBloqueada, carrera: Carrera,
                       franjas: Iterable[FranjaHoraria], motivo: str) -> None:
        nuevo = RestriccionFranjaBloqueada(bloqueo.id, carrera.id, [f.id for f in franjas], motivo, bloqueo.prioridad)
        nuevo.activa = bloqueo.activa
        self.especificas.quitar(bloqueo)
        self.especificas.agregar(nuevo)
        self._guardar()

    def eliminar(self, restriccion: Restriccion) -> None:
        if not isinstance(restriccion, RestriccionFranjaBloqueada):
            raise ValueError("Las reglas institucionales no se eliminan; puede desactivarlas")
        self.especificas.quitar(restriccion)
        self._guardar()
