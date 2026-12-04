from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Iterable

if TYPE_CHECKING:
    from modelos.catalogo import CatalogoAcademico
    from modelos.horario import Horario
    from modelos.registros import Notificacion, RegistroBitacora
    from modelos.usuarios import Usuario
    from reglas.restricciones import Restriccion


# Segregación de interfaces: cada repositorio expone solo lo que sus clientes necesitan
class RepositorioCatalogo(ABC):
    @abstractmethod
    def cargar(self) -> CatalogoAcademico | None: ...

    @abstractmethod
    def guardar(self, catalogo: CatalogoAcademico) -> None: ...


class RepositorioHorarios(ABC):
    @abstractmethod
    def guardar(self, horario: Horario) -> None: ...

    @abstractmethod
    def obtener(self, carrera_id: str) -> Horario | None: ...

    @abstractmethod
    def listar(self) -> list[Horario]: ...


class PapeleraHorarios(ABC):
    @abstractmethod
    def eliminar(self, carrera_id: str) -> None: ...


class RepositorioUsuarios(ABC):
    @abstractmethod
    def listar(self) -> list[Usuario]: ...

    @abstractmethod
    def guardar(self, usuario: Usuario) -> None: ...

    @abstractmethod
    def eliminar(self, usuario_id: str) -> None: ...


class RepositorioRestricciones(ABC):
    @abstractmethod
    def cargar(self, catalogo: CatalogoAcademico) -> list[Restriccion]: ...

    @abstractmethod
    def guardar(self, restricciones: Iterable[Restriccion]) -> None: ...


class RepositorioEventos(ABC):
    @abstractmethod
    def registrar(self, registro: RegistroBitacora) -> None: ...

    @abstractmethod
    def listar(self, carrera_id: str | None = None) -> list[RegistroBitacora]: ...


class RepositorioNotificaciones(ABC):
    @abstractmethod
    def agregar(self, notificacion: Notificacion) -> None: ...

    @abstractmethod
    def listar(self, usuario_id: str) -> list[Notificacion]: ...

    @abstractmethod
    def marcar_leidas(self, usuario_id: str) -> None: ...
