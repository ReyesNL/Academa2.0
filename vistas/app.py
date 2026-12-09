from __future__ import annotations

import tkinter as tk
from typing import Callable

from presentadores.contratos import Navegador
from vistas.gestion import VentanaGestion
from vistas.login import PantallaLogin
from vistas.panel import PanelPrincipal
from vistas.tema import configurar_estilos


class VentanaPrincipal(tk.Tk, Navegador):
    def __init__(self, fabrica):
        super().__init__()
        self.fabrica = fabrica
        self.title("Academa · Horarios académicos")
        configurar_estilos(self)
        ancho = min(1440, self.winfo_screenwidth() - 60)
        alto = min(900, self.winfo_screenheight() - 90)
        x = (self.winfo_screenwidth() - ancho) // 2
        y = max((self.winfo_screenheight() - alto) // 2 - 20, 0)
        self.geometry(f"{ancho}x{alto}+{x}+{y}")
        self.minsize(1080, 640)
        if self.winfo_screenheight() <= 900:
            try:
                self.state("zoomed")
            except tk.TclError:
                pass
        self._pantalla: tk.Widget | None = None
        self.mostrar_login()

    # Se destruye la pantalla actual y se muestra la nueva en la misma ventana
    def _cambiar_pantalla(self, crear: Callable[[], tk.Widget]) -> None:
        if self._pantalla is not None:
            self._pantalla.destroy()
        self._pantalla = crear()
        self._pantalla.pack(fill="both", expand=True)

    def mostrar_login(self) -> None:
        self._cambiar_pantalla(lambda: PantallaLogin(self, self.fabrica, self))

    def mostrar_panel(self) -> None:
        self._cambiar_pantalla(lambda: PanelPrincipal(self, self.fabrica, self))

    def abrir_gestion(self, al_cerrar: Callable[[], None]) -> None:
        VentanaGestion(self, self.fabrica, al_cerrar)
