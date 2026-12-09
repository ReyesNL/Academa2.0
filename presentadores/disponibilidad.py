from __future__ import annotations

from modelos.tiempo import Dia
from presentadores.contratos import VistaDisponibilidad
from servicios.fachada import FachadaAcadema


class PresentadorDisponibilidad:
    tipo_vista = "disponibilidad"

    def __init__(self, vista: VistaDisponibilidad, fachada: FachadaAcadema):
        self.vista = vista
        self.fachada = fachada
        self.catalogo = fachada.catalogo
        self.gestion = fachada.gestion()
        self._recursos: dict = {}
        self._seleccion = ""
        self._celdas: dict[tuple[int, int], str] = {}

    def iniciar(self) -> None:
        self._recursos = {f"Docente · {d.nombre} ({d.facultad.id})": d for d in self.catalogo.docentes}
        self._recursos.update({f"Espacio · {a.nombre} ({a.facultad.id})": a for a in self.catalogo.aulas})
        if self._seleccion not in self._recursos:
            self._seleccion = next(iter(self._recursos), "")
        self.vista.mostrar_recursos(list(self._recursos), self._seleccion)
        self.refrescar()

    def seleccionar(self, nombre: str) -> None:
        if nombre in self._recursos:
            self._seleccion = nombre
            self.refrescar()

    def refrescar(self) -> None:
        recurso = self._recursos.get(self._seleccion)
        franjas = self.catalogo.franjas
        horas = sorted({(f.hora_inicio, f.hora_fin) for f in franjas})
        dias = list(Dia)
        self._celdas, celdas = {}, {}
        if recurso is not None:
            actividades = {a.franja.id: a for a in getattr(recurso, "actividades", ())}
            for f in franjas:
                posicion = (horas.index((f.hora_inicio, f.hora_fin)), dias.index(f.dia))
                self._celdas[posicion] = f.id
                if f.id in actividades:
                    celdas[posicion] = (actividades[f.id].tipo.value, "actividad", f.id)
                elif recurso.disponibilidad.esta_disponible(f):
                    celdas[posicion] = ("Disponible", "libre", f.id)
                else:
                    celdas[posicion] = ("No disponible", "bloqueada", f.id)
        conteo = {e: sum(1 for _, estilo, _ in celdas.values() if estilo == e) for e in ("libre", "bloqueada", "actividad")}
        resumen = (f"{conteo['libre']} disponibles · {conteo['bloqueada']} bloqueadas · {conteo['actividad']} con "
                   "actividades. Haga clic en una franja para cambiarla; los horarios ya generados mostrarán el "
                   "conflicto hasta regenerarlos.")
        self.vista.mostrar_grilla([d.value for d in dias], horas, celdas, resumen if recurso is not None else "")

    # Un clic en la grilla cambia la franja entre disponible y bloqueada
    def alternar(self, fila: int, columna: int) -> None:
        recurso = self._recursos.get(self._seleccion)
        franja = self.catalogo.franja(self._celdas.get((fila, columna), ""))
        if recurso is None or franja is None:
            return
        if any(a.franja == franja for a in getattr(recurso, "actividades", ())):
            self.vista.mostrar_error("En esa franja hay una tutoría o actividad registrada. Modifíquela en la "
                                     "pestaña Actividades.")
            return
        self.gestion.catalogo.alternar_disponibilidad(recurso, franja)
        self.refrescar()
