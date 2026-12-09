from __future__ import annotations

from typing import Iterable

from modelos.tiempo import FranjaHoraria


class Disponibilidad:
    def __init__(self, franjas_bloqueadas: Iterable[str] = ()):
        # Solo se guardan las franjas bloqueadas; el resto se considera libre
        self.__bloqueadas: set[str] = set(franjas_bloqueadas)

    def registrar(self, franja: FranjaHoraria, disponible: bool) -> None:
        if disponible:
            self.__bloqueadas.discard(franja.id)
        else:
            self.__bloqueadas.add(franja.id)

    def alternar(self, franja: FranjaHoraria) -> bool:
        self.registrar(franja, not self.esta_disponible(franja))
        return self.esta_disponible(franja)

    def esta_disponible(self, franja: FranjaHoraria) -> bool:
        return franja.id not in self.__bloqueadas

    def conservar(self, ids_validos: Iterable[str]) -> None:
        self.__bloqueadas &= set(ids_validos)

    @property
    def bloqueadas(self) -> frozenset[str]:
        return frozenset(self.__bloqueadas)

    def __len__(self) -> int:
        return len(self.__bloqueadas)
