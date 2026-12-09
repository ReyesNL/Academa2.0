from __future__ import annotations

from abc import ABC, abstractmethod

from modelos.academico import Docente
from modelos.espacios import Aula
from modelos.estados import TransicionInvalida
from modelos.horario import Horario, SesionClase
from modelos.tiempo import FranjaHoraria


# Patrón Command: cada cambio manual es un objeto que sabe ejecutarse y deshacerse
class Comando(ABC):
    @abstractmethod
    def ejecutar(self) -> None: ...

    @abstractmethod
    def deshacer(self) -> None: ...

    @property
    @abstractmethod
    def descripcion(self) -> str: ...


class ComandoModificarSesion(Comando):
    def __init__(self, horario: Horario, sesion: SesionClase, franja: FranjaHoraria, aula: Aula, docente: Docente):
        self.horario = horario
        self.sesion = sesion
        self.nueva = (franja, aula, docente)
        self.anterior = (sesion.franja, sesion.aula, sesion.docente)

    def ejecutar(self) -> None:
        self.horario.registrar_edicion()
        self.sesion.reasignar(*self.nueva)

    def deshacer(self) -> None:
        if not self.horario.editable:
            raise TransicionInvalida("El horario ya no se puede modificar")
        self.sesion.reasignar(*self.anterior)

    @property
    def descripcion(self) -> str:
        franja, aula, docente = self.nueva
        return (f"{self.sesion.materia.nombre} (paralelo {self.sesion.curso.nombre}) → "
                f"{franja}, {aula.nombre}, {docente.nombre}")


# Pila de comandos: el último cambio es el primero que se deshace
class HistorialComandos:
    def __init__(self):
        self.__pila: list[Comando] = []

    def ejecutar(self, comando: Comando) -> None:
        comando.ejecutar()
        self.__pila.append(comando)

    def deshacer(self) -> Comando | None:
        if not self.__pila:
            return None
        comando = self.__pila[-1]
        comando.deshacer()
        self.__pila.pop()
        return comando

    @property
    def puede_deshacer(self) -> bool:
        return bool(self.__pila)

    def limpiar(self) -> None:
        self.__pila.clear()
