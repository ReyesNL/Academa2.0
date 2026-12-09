from __future__ import annotations

from abc import ABC, abstractmethod

from modelos.academico import Facultad
from modelos.espacios import Aula, Laboratorio


# Patrón Abstract Factory: cada facultad crea su propia familia de espacios (aulas y laboratorios)
class FabricaEspacios(ABC):
    def __init__(self, facultad: Facultad):
        self.facultad = facultad

    @property
    @abstractmethod
    def especialidades(self) -> tuple[str, ...]: ...

    @abstractmethod
    def caracteristicas_aula(self) -> list[str]: ...

    @abstractmethod
    def equipamiento(self, especialidad: str) -> list[str]: ...

    def crear_aula(self, id: str, nombre: str, capacidad: int = 40) -> Aula:
        return Aula(id, nombre, capacidad, self.facultad, self.caracteristicas_aula())

    def crear_laboratorio(self, id: str, nombre: str, capacidad: int = 35,
                          especialidad: str | None = None) -> Laboratorio:
        especialidad = especialidad or self.especialidades[0]
        if especialidad not in self.especialidades:
            raise ValueError(f"{self.facultad.nombre} no tiene laboratorios de {especialidad}. "
                             f"Opciones: {', '.join(self.especialidades)}")
        return Laboratorio(id, nombre, capacidad, self.facultad, especialidad, self.equipamiento(especialidad))


class FabricaInformatica(FabricaEspacios):
    especialidades = ("Cómputo",)

    def caracteristicas_aula(self):
        return ["proyector", "pizarra"]

    def equipamiento(self, especialidad):
        return ["computadoras", "proyector", "red"]


class FabricaMedicina(FabricaEspacios):
    especialidades = ("Anatomía", "Simulación clínica")

    def caracteristicas_aula(self):
        return ["proyector"]

    def equipamiento(self, especialidad):
        if especialidad == "Anatomía":
            return ["mesas de disección", "modelos anatómicos"]
        return ["simuladores de paciente", "camillas"]


class FabricaQuimica(FabricaEspacios):
    especialidades = ("Química",)

    def caracteristicas_aula(self):
        return ["proyector"]

    def equipamiento(self, especialidad):
        return ["campana extractora", "balanzas", "reactivos"]


class FabricaGenerica(FabricaEspacios):
    especialidades = ("General",)

    def caracteristicas_aula(self):
        return []

    def equipamiento(self, especialidad):
        return []


FABRICAS = {"FCI": FabricaInformatica, "FCM": FabricaMedicina, "FCQ": FabricaQuimica}


# Si la facultad no tiene fábrica propia se usa la genérica
def obtener_fabrica(facultad: Facultad) -> FabricaEspacios:
    return FABRICAS.get(facultad.id, FabricaGenerica)(facultad)
