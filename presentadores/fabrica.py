from __future__ import annotations

from presentadores.contratos import Navegador, VistaLogin, VistaPanel
from presentadores.disponibilidad import PresentadorDisponibilidad
from presentadores.gestion import (PresentadorActividades, PresentadorCarreras, PresentadorDocentes,
                                   PresentadorEspacios, PresentadorJornadas, PresentadorMaterias,
                                   PresentadorParalelos, PresentadorRestricciones, PresentadorUsuarios)
from presentadores.login import PresentadorLogin
from presentadores.panel import PresentadorPanel
from servicios.fachada import FachadaAcadema


# Las vistas piden su presentador aquí y nunca conocen la fachada ni los servicios
class FabricaPresentadores:
    PESTANAS = {
        "Carreras": PresentadorCarreras,
        "Materias": PresentadorMaterias,
        "Paralelos": PresentadorParalelos,
        "Docentes": PresentadorDocentes,
        "Disponibilidad": PresentadorDisponibilidad,
        "Actividades": PresentadorActividades,
        "Espacios": PresentadorEspacios,
        "Jornadas": PresentadorJornadas,
        "Restricciones": PresentadorRestricciones,
        "Usuarios": PresentadorUsuarios,
    }

    def __init__(self, fachada: FachadaAcadema):
        self.__fachada = fachada

    def login(self, vista: VistaLogin, navegador: Navegador) -> PresentadorLogin:
        return PresentadorLogin(vista, self.__fachada, navegador)

    def panel(self, vista: VistaPanel, navegador: Navegador) -> PresentadorPanel:
        return PresentadorPanel(vista, self.__fachada, navegador)

    @property
    def pestanas_gestion(self) -> list[tuple[str, str]]:
        return [(nombre, clase.tipo_vista) for nombre, clase in self.PESTANAS.items()]

    def gestion(self, nombre: str, vista):
        return self.PESTANAS[nombre](vista, self.__fachada)
