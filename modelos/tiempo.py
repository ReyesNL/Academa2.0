from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from functools import total_ordering

from modelos.base import Entidad


class Dia(Enum):
    LUNES = "Lunes"
    MARTES = "Martes"
    MIERCOLES = "Miércoles"
    JUEVES = "Jueves"
    VIERNES = "Viernes"

    @property
    def orden(self) -> int:
        return list(Dia).index(self)

    @property
    def abreviatura(self) -> str:
        return self.name[:3]


# Inmutable (frozen) y ordenable por día y hora gracias a __lt__
@total_ordering
@dataclass(frozen=True)
class FranjaHoraria:
    id: str
    dia: Dia
    hora_inicio: str
    hora_fin: str
    jornada: str

    @property
    def duracion_horas(self) -> int:
        return int(self.hora_fin[:2]) - int(self.hora_inicio[:2])

    @property
    def rango(self) -> str:
        return f"{self.hora_inicio} - {self.hora_fin}"

    def __lt__(self, otra: FranjaHoraria) -> bool:
        return (self.dia.orden, self.hora_inicio) < (otra.dia.orden, otra.hora_inicio)

    def __str__(self) -> str:
        return f"{self.dia.value} {self.rango}"


class JornadaAcademica(Entidad):
    def __init__(self, id: str, nombre: str, hora_inicio: str, hora_fin: str, duracion_franja: int = 2):
        super().__init__(id, nombre)
        self.configurar(hora_inicio, hora_fin, duracion_franja)

    def configurar(self, hora_inicio: str, hora_fin: str, duracion_franja: int = 2) -> None:
        inicio, fin = self._hora(hora_inicio), self._hora(hora_fin)
        if not 1 <= duracion_franja <= 4:
            raise ValueError("La duración de cada franja debe estar entre 1 y 4 horas")
        if fin - inicio < duracion_franja:
            raise ValueError("La jornada debe durar al menos una franja completa")
        self.__inicio, self.__fin, self.__duracion = inicio, fin, duracion_franja

    @staticmethod
    def _hora(texto: str) -> int:
        texto = str(texto).strip()
        if len(texto) <= 2 and texto.isdigit():
            texto = f"{int(texto):02d}:00"
        if not re.fullmatch(r"([01]\d|2[0-3]):00", texto):
            raise ValueError(f"Hora no válida: «{texto}». Use horas completas, por ejemplo 07:00")
        return int(texto[:2])

    @property
    def hora_inicio(self) -> str:
        return f"{self.__inicio:02d}:00"

    @property
    def hora_fin(self) -> str:
        return f"{self.__fin:02d}:00"

    @property
    def duracion_franja(self) -> int:
        return self.__duracion

    @property
    def franjas(self) -> list[FranjaHoraria]:
        return [FranjaHoraria(f"{dia.abreviatura}-{hora:02d}", dia, f"{hora:02d}:00",
                              f"{hora + self.__duracion:02d}:00", self.nombre)
                for dia in Dia
                for hora in range(self.__inicio, self.__fin - self.__duracion + 1, self.__duracion)]

    def se_superpone(self, otra: JornadaAcademica) -> bool:
        return self.__inicio < otra.__fin and otra.__inicio < self.__fin

    def describir(self) -> str:
        return (f"{self.nombre}: {self.hora_inicio} a {self.hora_fin}, "
                f"franjas de {self.__duracion} h ({len(self.franjas) // len(Dia)} por día)")
