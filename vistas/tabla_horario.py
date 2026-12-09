from __future__ import annotations

import tkinter as tk
from typing import Callable

from presentadores.modelos_vista import CeldaSesion, DatosTabla
from vistas.tema import COLORES, FUENTE, color_materia, limpiar


class TablaHorario(tk.Frame):
    def __init__(self, master, al_abrir_sesion: Callable[[int], None]):
        super().__init__(master, bg=COLORES["borde"])
        self.al_abrir_sesion = al_abrir_sesion

    def mostrar_mensaje(self, texto: str) -> None:
        self._limpiar()
        tk.Label(self, text=texto, bg=COLORES["celda_vacia"], fg=COLORES["texto_suave"], font=(FUENTE, 11),
                 wraplength=560, justify="center").grid(row=0, column=0, sticky="nsew", padx=1, pady=1)
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

    def mostrar(self, datos: DatosTabla) -> None:
        self._limpiar()
        self._encabezado("Hora", 0, 0)
        for columna, dia in enumerate(datos.columnas, 1):
            self._encabezado(dia, 0, columna)

        fila_grid, fin_anterior = 1, None
        for fila, (inicio, fin) in enumerate(datos.filas):
            # Si hay un hueco entre franjas se dibuja una fila de receso
            if fin_anterior and inicio != fin_anterior:
                tk.Label(self, text=f"{fin_anterior} - {inicio}  ·  Receso", bg=COLORES["receso"],
                         fg=COLORES["texto_suave"], font=(FUENTE, 8)
                         ).grid(row=fila_grid, column=0, columnspan=len(datos.columnas) + 1, sticky="nsew", padx=1,
                                pady=1)
                fila_grid += 1
            tk.Label(self, text=f"{inicio}\n{fin}", bg=COLORES["encabezado_tabla"], fg=COLORES["texto"],
                     font=(FUENTE, 9, "bold")).grid(row=fila_grid, column=0, sticky="nsew", padx=1, pady=1)
            for columna in range(len(datos.columnas)):
                celda = self._celda(datos.celdas.get((fila, columna), []), datos.bloqueadas.get((fila, columna)),
                                    datos.editable)
                celda.grid(row=fila_grid, column=columna + 1, sticky="nsew", padx=1, pady=1)
            self.rowconfigure(fila_grid, weight=1, uniform="franja", minsize=52)
            fila_grid, fin_anterior = fila_grid + 1, fin

        self.columnconfigure(0, weight=0, minsize=62)
        for columna in range(1, len(datos.columnas) + 1):
            self.columnconfigure(columna, weight=1, uniform="dia")

    def _limpiar(self) -> None:
        limpiar(self)
        columnas, filas = self.grid_size()
        for i in range(columnas):
            self.columnconfigure(i, weight=0, minsize=0, uniform="")
        for i in range(filas):
            self.rowconfigure(i, weight=0, minsize=0, uniform="")

    def _encabezado(self, texto: str, fila: int, columna: int) -> None:
        tk.Label(self, text=texto, bg=COLORES["encabezado_tabla"], fg=COLORES["texto"], font=(FUENTE, 10, "bold"),
                 pady=5).grid(row=fila, column=columna, sticky="nsew", padx=1, pady=1)

    def _celda(self, sesiones: list[CeldaSesion], bloqueo: str | None, editable: bool) -> tk.Frame:
        if sesiones:
            fondo = color_materia(sesiones[0].color)
        else:
            fondo = COLORES["no_disponible"] if bloqueo else COLORES["celda_vacia"]
        celda = tk.Frame(self, bg=fondo, padx=4, pady=2)
        contenido = tk.Frame(celda, bg=fondo)
        contenido.pack(expand=True)

        if bloqueo and not sesiones:
            tk.Label(contenido, text=bloqueo, bg=fondo, fg=COLORES["texto_suave"], font=(FUENTE, 8, "italic"),
                     wraplength=160).pack()
        compacta = len(sesiones) > 1
        for sesion in sesiones:
            fondo_sesion = color_materia(sesion.color)
            titulo = tk.Label(contenido, text=sesion.titulo, bg=fondo_sesion, fg=COLORES["texto"],
                              font=(FUENTE, 8 if compacta else 9, "bold"), padx=3 if compacta else 0)
            titulo.pack(pady=(0, 1) if compacta else 0)
            etiquetas = [titulo]
            if not compacta:
                detalle = tk.Label(contenido, text=sesion.detalle, bg=fondo, fg=COLORES["texto"], font=(FUENTE, 8),
                                   justify="center", wraplength=170)
                detalle.pack()
                etiquetas += [detalle, contenido, celda]
            if editable:
                for widget in etiquetas:
                    widget.configure(cursor="hand2")
                    widget.bind("<Double-Button-1>", lambda _e, i=sesion.sesion_id: self.al_abrir_sesion(i))
        return celda
