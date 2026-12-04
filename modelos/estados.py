from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from modelos.horario import Horario


class TransicionInvalida(Exception):
    pass


def _fecha(valor) -> str:
    return valor.strftime("%d/%m/%Y %H:%M") if valor else "-"


# Patrón State: cada estado decide qué se puede hacer con el horario
class EstadoHorario(ABC):
    clave = ""
    etiqueta = ""
    permite_edicion = False
    permite_revision = False
    permite_envio = False
    es_final = False

    def editar(self, horario: Horario) -> EstadoHorario:
        raise TransicionInvalida(f"Un horario {self.etiqueta.lower()} no se puede modificar")

    def enviar(self, horario: Horario) -> EstadoHorario:
        raise TransicionInvalida(f"Un horario {self.etiqueta.lower()} no se puede enviar a aprobación")

    def aprobar(self, horario: Horario) -> EstadoHorario:
        raise TransicionInvalida(f"Un horario {self.etiqueta.lower()} no se puede aprobar")

    def rechazar(self, horario: Horario) -> EstadoHorario:
        raise TransicionInvalida(f"Un horario {self.etiqueta.lower()} no se puede rechazar")

    @abstractmethod
    def describir(self, horario: Horario) -> str: ...

    @staticmethod
    def desde_clave(clave: str) -> EstadoHorario:
        for clase in EstadoHorario.__subclasses__():
            if clase.clave == clave:
                return clase()
        raise ValueError(f"Estado desconocido: {clave}")

    def __eq__(self, otro) -> bool:
        return type(self) is type(otro)

    def __hash__(self) -> int:
        return hash(self.clave)

    def __str__(self) -> str:
        return self.etiqueta


class EstadoBorrador(EstadoHorario):
    clave = "BORRADOR"
    etiqueta = "En edición"
    permite_edicion = True
    permite_envio = True

    def editar(self, horario):
        return self

    def enviar(self, horario):
        return EstadoPendiente()

    def describir(self, horario):
        return (f"Versión {horario.version} generada el {_fecha(horario.fecha_generacion)}. "
                "Revise la propuesta, ajústela si hace falta y envíela a aprobación.")


class EstadoPendiente(EstadoHorario):
    clave = "PENDIENTE"
    etiqueta = "Pendiente de aprobación"
    permite_edicion = True
    permite_revision = True

    def editar(self, horario):
        return self

    def aprobar(self, horario):
        return EstadoAprobado()

    def rechazar(self, horario):
        return EstadoRechazado()

    def describir(self, horario):
        return (f"Versión {horario.version} enviada a revisión. "
                "Esperando la aprobación del director de carrera.")


class EstadoAprobado(EstadoHorario):
    clave = "APROBADO"
    etiqueta = "Aprobado"
    es_final = True

    def describir(self, horario):
        texto = f"Versión {horario.version} aprobada por {horario.revisado_por} el {_fecha(horario.fecha_revision)}."
        return f"{texto}  Observación: {horario.observacion}" if horario.observacion else texto


class EstadoRechazado(EstadoHorario):
    clave = "RECHAZADO"
    etiqueta = "Rechazado"
    permite_edicion = True
    permite_envio = True

    def editar(self, horario):
        return EstadoBorrador()

    def enviar(self, horario):
        return EstadoPendiente()

    def describir(self, horario):
        return (f"Rechazado por {horario.revisado_por} el {_fecha(horario.fecha_revision)}.  "
                f"Motivo: {horario.observacion}")
