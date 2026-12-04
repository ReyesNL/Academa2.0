from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Accion:
    clave: str
    texto: str
    estilo: str = "secundario"


@dataclass
class NodoCarrera:
    id: str
    nombre: str
    estado: str
    estilo: str


@dataclass
class NodoFacultad:
    id: str
    nombre: str
    carreras: list[NodoCarrera] = field(default_factory=list)


@dataclass
class CeldaSesion:
    sesion_id: int
    titulo: str
    detalle: str
    color: int


@dataclass
class DatosTabla:
    columnas: list[str]
    filas: list[tuple[str, str]]
    celdas: dict[tuple[int, int], list[CeldaSesion]] = field(default_factory=dict)
    bloqueadas: dict[tuple[int, int], str] = field(default_factory=dict)
    editable: bool = False


@dataclass
class ItemLeyenda:
    nombre: str
    detalle: str
    lineas: list[str]
    color: int


@dataclass
class Campo:
    nombre: str
    etiqueta: str
    tipo: str = "texto"
    opciones: list[str] = field(default_factory=list)
    ayuda: str = ""


@dataclass
class DatosEdicion:
    titulo: str
    subtitulo: str
    franjas: list[tuple[str, str]]
    aulas: list[tuple[str, str]]
    docentes: list[tuple[str, str]]
    franja: str
    aula: str
    docente: str
