from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from presentadores.contratos import VistaLogin
from vistas.tema import FUENTE


class PantallaLogin(ttk.Frame, VistaLogin):
    def __init__(self, master, fabrica, navegador):
        super().__init__(master, style="Fondo.TFrame")
        self.presentador = fabrica.login(self, navegador)
        self.usuario = tk.StringVar()
        self.contrasena = tk.StringVar()

        tarjeta = ttk.Frame(self, style="Tarjeta.TFrame", padding=(44, 36))
        tarjeta.place(relx=0.5, rely=0.47, anchor="center")
        ttk.Label(tarjeta, text="ACADEMA", style="Logo.TLabel").pack()
        ttk.Label(tarjeta, text="Planificación automática de horarios académicos", style="Suave.TLabel").pack(
            pady=(0, 26))

        ttk.Label(tarjeta, text="Usuario", style="Seccion.TLabel").pack(anchor="w")
        self.campo_usuario = ttk.Entry(tarjeta, textvariable=self.usuario, width=34, font=(FUENTE, 11))
        self.campo_usuario.pack(fill="x", pady=(4, 14))
        ttk.Label(tarjeta, text="Contraseña", style="Seccion.TLabel").pack(anchor="w")
        self.campo_contrasena = ttk.Entry(tarjeta, textvariable=self.contrasena, show="•", width=34,
                                          font=(FUENTE, 11))
        self.campo_contrasena.pack(fill="x", pady=(4, 6))
        self.mensaje = ttk.Label(tarjeta, text="", style="Error.TLabel")
        self.mensaje.pack(anchor="w", pady=(0, 10))
        ttk.Button(tarjeta, text="Ingresar", style="Primario.TButton", command=self._ingresar).pack(fill="x")
        ttk.Label(tarjeta, text="Usuarios de prueba: ver README.md", style="Suave.TLabel").pack(pady=(18, 0))

        # Enter pasa al campo de contraseña y luego ingresa
        self.campo_usuario.bind("<Return>", lambda _e: self.campo_contrasena.focus_set())
        self.campo_contrasena.bind("<Return>", lambda _e: self._ingresar())
        self.after(50, self.campo_usuario.focus_set)

    def _ingresar(self) -> None:
        self.mensaje.config(text="")
        self.presentador.ingresar(self.usuario.get(), self.contrasena.get())

    def mostrar_error(self, mensaje: str) -> None:
        self.mensaje.config(text=mensaje)

    def limpiar_contrasena(self) -> None:
        self.contrasena.set("")
        self.campo_contrasena.focus_set()
