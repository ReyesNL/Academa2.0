from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from presentadores.modelos_vista import (Accion, Campo, DatosEdicion, DatosTabla, ItemLeyenda, NodoFacultad)

AlConfirmar = Callable[..., "str | None"]


# MVP: el presentador solo conoce estas interfaces; las ventanas Tkinter las implementan
class Navegador(ABC):
    @abstractmethod
    def mostrar_login(self) -> None: ...

    @abstractmethod
    def mostrar_panel(self) -> None: ...

    @abstractmethod
    def abrir_gestion(self, al_cerrar: Callable[[], None]) -> None: ...


class VistaLogin(ABC):
    @abstractmethod
    def mostrar_error(self, mensaje: str) -> None: ...

    @abstractmethod
    def limpiar_contrasena(self) -> None: ...


class VistaDialogos(ABC):
    @abstractmethod
    def mostrar_error(self, titulo: str, mensaje: str) -> None: ...

    @abstractmethod
    def informar(self, titulo: str, mensaje: str) -> None: ...

    @abstractmethod
    def confirmar(self, titulo: str, mensaje: str) -> bool: ...


class VistaPanel(VistaDialogos):
    @abstractmethod
    def mostrar_usuario(self, nombre: str, detalle: str, puede_gestionar: bool, puede_generar: bool) -> None: ...

    @abstractmethod
    def mostrar_arbol(self, facultades: list[NodoFacultad], resumen: str) -> None: ...

    @abstractmethod
    def seleccionar_carrera(self, carrera_id: str) -> None: ...

    @abstractmethod
    def mostrar_carrera(self, titulo: str, subtitulo: str) -> None: ...

    @abstractmethod
    def mostrar_estado(self, etiqueta: str, estilo: str, detalle: str) -> None: ...

    @abstractmethod
    def mostrar_acciones(self, acciones: list[Accion], extras: list[Accion]) -> None: ...

    @abstractmethod
    def mostrar_validacion(self, texto: str, estilo: str, con_detalle: bool) -> None: ...

    @abstractmethod
    def mostrar_vistas(self, opciones: list[str], seleccion: str) -> None: ...

    @abstractmethod
    def mostrar_tabla(self, datos: DatosTabla, resumen: str) -> None: ...

    @abstractmethod
    def mostrar_mensaje(self, mensaje: str) -> None: ...

    @abstractmethod
    def mostrar_leyenda(self, items: list[ItemLeyenda]) -> None: ...

    @abstractmethod
    def mostrar_notificaciones(self, pendientes: int) -> None: ...

    @abstractmethod
    def elegir_estrategia(self, titulo: str, opciones: list[tuple[str, str]]) -> str | None: ...

    @abstractmethod
    def pedir_revision(self, titulo: str, mensaje: str, obligatoria: bool, texto_boton: str, estilo: str,
                       al_confirmar: AlConfirmar) -> None: ...

    @abstractmethod
    def editar_sesion(self, datos: DatosEdicion, al_evaluar: Callable[[str, str, str], list[tuple[bool, str]]],
                      al_guardar: AlConfirmar) -> None: ...

    @abstractmethod
    def pedir_ruta_guardado(self, nombre: str, tipos: list[tuple[str, str]]) -> str | None: ...

    @abstractmethod
    def mostrar_lista(self, titulo: str, columnas: list[tuple[str, int]], filas: list[list[str]]) -> None: ...

    @abstractmethod
    def pedir_cambio_contrasena(self, al_confirmar: AlConfirmar) -> None: ...

    @abstractmethod
    def ocupado(self, activo: bool) -> None: ...


class VistaCrud(ABC):
    @abstractmethod
    def configurar(self, columnas: list[tuple[str, int]], filtros: list[str], filtro: str,
                   acciones_extra: list[tuple[str, str]]) -> None: ...

    @abstractmethod
    def mostrar_filas(self, filas: list[tuple[str, list[str]]]) -> None: ...

    @abstractmethod
    def abrir_formulario(self, titulo: str, campos: list[Campo], valores: dict, al_guardar: AlConfirmar) -> None: ...

    @abstractmethod
    def confirmar(self, titulo: str, mensaje: str) -> bool: ...

    @abstractmethod
    def mostrar_error(self, mensaje: str) -> None: ...

    @abstractmethod
    def informar(self, mensaje: str) -> None: ...


class VistaDisponibilidad(ABC):
    @abstractmethod
    def mostrar_recursos(self, opciones: list[str], seleccion: str) -> None: ...

    @abstractmethod
    def mostrar_grilla(self, columnas: list[str], filas: list[tuple[str, str]],
                       celdas: dict[tuple[int, int], tuple[str, str, str]], resumen: str) -> None: ...

    @abstractmethod
    def mostrar_error(self, mensaje: str) -> None: ...
