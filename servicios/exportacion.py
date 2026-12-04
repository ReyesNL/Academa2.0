from __future__ import annotations

import csv
import html
import io
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path

from modelos.horario import Horario


class FuenteTabular(ABC):
    @property
    @abstractmethod
    def titulo(self) -> str: ...

    @property
    @abstractmethod
    def subtitulo(self) -> str: ...

    @abstractmethod
    def encabezados(self) -> list[str]: ...

    @abstractmethod
    def filas(self) -> list[list[str]]: ...


# Patrón Adapter: el exportador espera una FuenteTabular y el horario no lo es; el adaptador los une
class AdaptadorHorario(FuenteTabular):
    def __init__(self, horario: Horario):
        self.__horario = horario

    @property
    def titulo(self) -> str:
        return f"Horario de {self.__horario.carrera.nombre}"

    @property
    def subtitulo(self) -> str:
        h = self.__horario
        revision = f" por {h.revisado_por}" if h.revisado_por else ""
        return f"{h.carrera.facultad.nombre} · Versión {h.version} · {h.estado.etiqueta}{revision}"

    def encabezados(self) -> list[str]:
        return ["Nivel", "Paralelo", "Día", "Inicio", "Fin", "Materia", "Tipo de sesión", "Docente", "Espacio"]

    def filas(self) -> list[list[str]]:
        sesiones = sorted(self.__horario, key=lambda s: (s.curso.nivel, s.curso.nombre, s.franja))
        return [[str(s.curso.nivel), s.curso.nombre, s.franja.dia.value, s.franja.hora_inicio, s.franja.hora_fin,
                 s.materia.nombre, "Práctica" if s.requiere_laboratorio else "Teórica", s.docente.nombre,
                 s.aula.nombre] for s in sesiones]


# Patrón Template Method: exportar() fija los pasos y cada formato escribe los suyos
class Exportador(ABC):
    formato = ""
    extension = ""

    def exportar(self, fuente: FuenteTabular, ruta: str | Path) -> Path:
        ruta = Path(ruta)
        if ruta.suffix.lower() != self.extension:
            ruta = ruta.with_suffix(self.extension)
        partes = [self._inicio(fuente), *(self._fila(f) for f in fuente.filas()), self._fin(fuente)]
        ruta.write_text("".join(partes), encoding="utf-8-sig" if self.extension == ".csv" else "utf-8")
        return ruta

    @abstractmethod
    def _inicio(self, fuente: FuenteTabular) -> str: ...

    @abstractmethod
    def _fila(self, fila: list[str]) -> str: ...

    def _fin(self, fuente: FuenteTabular) -> str:
        return ""


class ExportadorCSV(Exportador):
    formato, extension = "CSV (Excel)", ".csv"

    @staticmethod
    def _linea(valores: list[str]) -> str:
        salida = io.StringIO()
        csv.writer(salida, delimiter=";", lineterminator="\n").writerow(valores)
        return salida.getvalue()

    def _inicio(self, fuente):
        return self._linea(fuente.encabezados())

    def _fila(self, fila):
        return self._linea(fila)


class ExportadorHTML(Exportador):
    formato, extension = "HTML (imprimible)", ".html"

    def _inicio(self, fuente):
        columnas = "".join(f"<th>{html.escape(c)}</th>" for c in fuente.encabezados())
        return (f"<!DOCTYPE html><html lang='es'><head><meta charset='utf-8'><title>{html.escape(fuente.titulo)}</title>"
                "<style>body{font-family:Segoe UI,Arial,sans-serif;margin:32px;color:#1d2939}"
                "h1{color:#1f4e79;margin:0}p{color:#667085}table{border-collapse:collapse;width:100%;margin-top:16px}"
                "th{background:#1f4e79;color:#fff;text-align:left;padding:8px}"
                "td{border-bottom:1px solid #d8dee8;padding:7px 8px}tr:nth-child(even) td{background:#f2f4f8}"
                "</style></head><body>"
                f"<h1>{html.escape(fuente.titulo)}</h1><p>{html.escape(fuente.subtitulo)}</p>"
                f"<table><thead><tr>{columnas}</tr></thead><tbody>")

    def _fila(self, fila):
        return "<tr>" + "".join(f"<td>{html.escape(v)}</td>" for v in fila) + "</tr>"

    def _fin(self, fuente):
        return (f"</tbody></table><p>Generado por Academa el {datetime.now():%d/%m/%Y %H:%M}</p>"
                "</body></html>")


class ServicioExportacion:
    def __init__(self, exportadores: list[Exportador]):
        self.__exportadores = {e.formato: e for e in exportadores}

    @property
    def formatos(self) -> list[tuple[str, str]]:
        return [(e.formato, e.extension) for e in self.__exportadores.values()]

    def exportar(self, horario: Horario, formato: str, ruta: str | Path) -> Path:
        return self.__exportadores[formato].exportar(AdaptadorHorario(horario), ruta)

    def formato_de_extension(self, extension: str) -> str:
        for e in self.__exportadores.values():
            if e.extension == extension.lower():
                return e.formato
        return next(iter(self.__exportadores))
