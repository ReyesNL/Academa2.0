from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from presentadores.contratos import VistaCrud, VistaDisponibilidad
from presentadores.modelos_vista import Campo
from vistas.dialogos import DialogoFormulario, avisar, avisar_error, preguntar
from vistas.tema import COLORES, ESTILOS_CHIP, FUENTE, limpiar


class VentanaGestion(tk.Toplevel):
    def __init__(self, master, fabrica, al_cerrar: Callable[[], None]):
        super().__init__(master)
        self.al_cerrar = al_cerrar
        self.title("Academa · Gestión académica")
        self.configure(bg=COLORES["fondo"])
        self.transient(master)
        ancho = min(1180, self.winfo_screenwidth() - 80)
        alto = min(680, self.winfo_screenheight() - 150)
        self.geometry(f"{ancho}x{alto}+{master.winfo_rootx() + 40}+{master.winfo_rooty() + 30}")
        self.minsize(960, 520)

        encabezado = ttk.Frame(self, style="Encabezado.TFrame", padding=(20, 10))
        encabezado.pack(fill="x")
        ttk.Label(encabezado, text="Gestión académica", style="EncabezadoTitulo.TLabel").pack(side="left")
        ttk.Label(encabezado, text="Datos que usa el generador de horarios", style="EncabezadoTexto.TLabel").pack(
            side="left", padx=(14, 0), pady=(5, 0))
        ttk.Button(encabezado, text="Cerrar", style="Encabezado.TButton", command=self.cerrar).pack(side="right")

        self.pestanas = ttk.Notebook(self)
        self.pestanas.pack(fill="both", expand=True, padx=12, pady=(4, 12))
        tipos = {"crud": PestanaCrud, "disponibilidad": PestanaDisponibilidad}
        self.vistas = []
        for nombre, tipo in fabrica.pestanas_gestion:
            vista = tipos[tipo](self.pestanas, fabrica, nombre)
            self.pestanas.add(vista, text=nombre)
            self.vistas.append(vista)
        self.pestanas.bind("<<NotebookTabChanged>>", self._al_cambiar)
        self.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.grab_set()

    def _al_cambiar(self, _evento=None) -> None:
        self.vistas[self.pestanas.index("current")].presentador.iniciar()

    def cerrar(self) -> None:
        self.grab_release()
        self.destroy()
        self.al_cerrar()


class PestanaCrud(ttk.Frame, VistaCrud):
    def __init__(self, master, fabrica, nombre: str):
        super().__init__(master, style="Blanco.TFrame", padding=14)
        self.filtro = tk.StringVar()
        barra = ttk.Frame(self, style="Blanco.TFrame")
        barra.pack(fill="x", pady=(0, 10))
        self.zona_filtro = ttk.Frame(barra, style="Blanco.TFrame")
        self.zona_filtro.pack(side="left")
        ttk.Label(self.zona_filtro, text="Mostrar:", style="Seccion.TLabel").pack(side="left")
        self.selector = ttk.Combobox(self.zona_filtro, textvariable=self.filtro, state="readonly", width=36)
        self.selector.pack(side="left", padx=8)
        self.selector.bind("<<ComboboxSelected>>", lambda _e: self.presentador.filtrar(self.filtro.get()))
        self.botones = ttk.Frame(barra, style="Blanco.TFrame")
        self.botones.pack(side="right")

        contenedor = ttk.Frame(self, style="Tarjeta.TFrame", padding=1)
        contenedor.pack(fill="both", expand=True)
        self.tabla = ttk.Treeview(contenedor, show="headings", selectmode="browse")
        barra_v = ttk.Scrollbar(contenedor, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra_v.set)
        self.tabla.pack(side="left", fill="both", expand=True)
        barra_v.pack(side="right", fill="y")
        self.tabla.bind("<Double-Button-1>", lambda _e: self._con_seleccion(self.presentador.editar))
        self.mensaje = ttk.Label(self, text="Doble clic en una fila para editarla.", style="Suave.TLabel")
        self.mensaje.pack(anchor="w", pady=(8, 0))

        self.presentador = fabrica.gestion(nombre, self)
        self.presentador.iniciar()

    def _con_seleccion(self, accion: Callable[[str], None]) -> None:
        seleccion = self.tabla.selection()
        if seleccion:
            accion(seleccion[0])
        else:
            self.mostrar_error("Seleccione una fila de la tabla")

    def configurar(self, columnas, filtros, filtro, acciones_extra) -> None:
        ids = [f"c{i}" for i in range(len(columnas))]
        self.tabla.configure(columns=ids)
        for id, (texto, ancho) in zip(ids, columnas):
            self.tabla.heading(id, text=texto, anchor="w")
            self.tabla.column(id, width=ancho, anchor="w", stretch=True)
        if filtros:
            self.selector.config(values=filtros)
            self.filtro.set(filtro)
            self.zona_filtro.pack(side="left")
        else:
            self.zona_filtro.pack_forget()
        limpiar(self.botones)
        acciones = [("Agregar", "Primario.TButton", self.presentador.agregar)]
        acciones += [("Editar", "Secundario.TButton", lambda: self._con_seleccion(self.presentador.editar))]
        acciones += [(texto, "Secundario.TButton",
                      lambda c=clave: self._con_seleccion(lambda id: self.presentador.accion_extra(c, id)))
                     for clave, texto in acciones_extra]
        acciones += [("Eliminar", "Peligro.TButton", lambda: self._con_seleccion(self.presentador.eliminar))]
        for texto, estilo, comando in acciones:
            ttk.Button(self.botones, text=texto, style=estilo, command=comando).pack(side="left", padx=(8, 0))

    def mostrar_filas(self, filas: list[tuple[str, list[str]]]) -> None:
        seleccion = self.tabla.selection()
        self.tabla.delete(*self.tabla.get_children())
        for clave, valores in filas:
            self.tabla.insert("", "end", iid=clave, values=valores)
        if seleccion and self.tabla.exists(seleccion[0]):
            self.tabla.selection_set(seleccion[0])
        self.mensaje.config(text=f"{len(filas)} registro(s). Doble clic en una fila para editarla.")

    def abrir_formulario(self, titulo: str, campos: list[Campo], valores: dict, al_guardar) -> None:
        DialogoFormulario(self, titulo, campos, valores, al_guardar)

    def confirmar(self, titulo: str, mensaje: str) -> bool:
        return preguntar(self, titulo, mensaje)

    def mostrar_error(self, mensaje: str) -> None:
        avisar_error(self, "Gestión académica", mensaje)

    def informar(self, mensaje: str) -> None:
        avisar(self, "Gestión académica", mensaje)


class PestanaDisponibilidad(ttk.Frame, VistaDisponibilidad):
    def __init__(self, master, fabrica, nombre: str):
        super().__init__(master, style="Blanco.TFrame", padding=14)
        self.recurso = tk.StringVar()
        barra = ttk.Frame(self, style="Blanco.TFrame")
        barra.pack(fill="x", pady=(0, 10))
        ttk.Label(barra, text="Docente o espacio:", style="Seccion.TLabel").pack(side="left")
        self.selector = ttk.Combobox(barra, textvariable=self.recurso, state="readonly", width=46)
        self.selector.pack(side="left", padx=8)
        self.selector.bind("<<ComboboxSelected>>", lambda _e: self.presentador.seleccionar(self.recurso.get()))
        leyenda = ttk.Frame(barra, style="Blanco.TFrame")
        leyenda.pack(side="right")
        for estilo, texto in (("libre", "Disponible"), ("bloqueada", "No disponible"), ("actividad", "Actividad")):
            color, fondo = ESTILOS_CHIP[estilo]
            tk.Label(leyenda, text=texto, fg=color, bg=fondo, font=(FUENTE, 9, "bold"), padx=8, pady=2).pack(
                side="left", padx=(6, 0))
        self.grilla = tk.Frame(self, bg=COLORES["borde"])
        self.grilla.pack(fill="both", expand=True)
        self.resumen = ttk.Label(self, text="", style="Suave.TLabel")
        self.resumen.pack(anchor="w", pady=(8, 0))
        self.presentador = fabrica.gestion(nombre, self)
        self.presentador.iniciar()

    def mostrar_recursos(self, opciones: list[str], seleccion: str) -> None:
        self.selector.config(values=opciones)
        self.recurso.set(seleccion)

    def mostrar_grilla(self, columnas, filas, celdas, resumen) -> None:
        limpiar(self.grilla)
        tk.Label(self.grilla, text="Hora", bg=COLORES["encabezado_tabla"], font=(FUENTE, 10, "bold"), pady=5).grid(
            row=0, column=0, sticky="nsew", padx=1, pady=1)
        for columna, dia in enumerate(columnas, 1):
            tk.Label(self.grilla, text=dia, bg=COLORES["encabezado_tabla"], font=(FUENTE, 10, "bold"), pady=5).grid(
                row=0, column=columna, sticky="nsew", padx=1, pady=1)
            self.grilla.columnconfigure(columna, weight=1, uniform="dia")
        for fila, (inicio, fin) in enumerate(filas):
            tk.Label(self.grilla, text=f"{inicio} - {fin}", bg=COLORES["encabezado_tabla"],
                     font=(FUENTE, 9, "bold"), padx=8).grid(row=fila + 1, column=0, sticky="nsew", padx=1, pady=1)
            self.grilla.rowconfigure(fila + 1, weight=1, uniform="fila")
            for columna in range(len(columnas)):
                texto, estilo, _franja = celdas.get((fila, columna), ("", "", ""))
                color, fondo = ESTILOS_CHIP.get(estilo, (COLORES["texto_suave"], COLORES["celda_vacia"]))
                celda = tk.Label(self.grilla, text=texto, fg=color, bg=fondo, font=(FUENTE, 9),
                                 cursor="hand2" if estilo in ("libre", "bloqueada") else "")
                celda.grid(row=fila + 1, column=columna + 1, sticky="nsew", padx=1, pady=1)
                if texto:
                    celda.bind("<Button-1>", lambda _e, f=fila, c=columna: self.presentador.alternar(f, c))
        self.resumen.config(text=resumen)

    def mostrar_error(self, mensaje: str) -> None:
        avisar_error(self, "Disponibilidad", mensaje)
