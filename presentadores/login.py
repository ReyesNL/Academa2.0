from __future__ import annotations

from presentadores.contratos import Navegador, VistaLogin
from servicios.autenticacion import CredencialesInvalidas
from servicios.fachada import FachadaAcadema


class PresentadorLogin:
    def __init__(self, vista: VistaLogin, fachada: FachadaAcadema, navegador: Navegador):
        self.vista = vista
        self.fachada = fachada
        self.navegador = navegador

    def ingresar(self, usuario: str, contrasena: str) -> None:
        if not usuario.strip() or not contrasena:
            self.vista.mostrar_error("Ingrese su usuario y contraseña")
            return
        try:
            self.fachada.iniciar_sesion(usuario, contrasena)
        except CredencialesInvalidas as error:
            self.vista.mostrar_error(str(error))
            self.vista.limpiar_contrasena()
            return
        # Credenciales correctas: se pasa a la pantalla del panel
        self.navegador.mostrar_panel()
