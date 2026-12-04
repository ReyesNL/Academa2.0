from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, ttk

from presentadores.contratos import VistaPanel
from presentadores.modelos_vista import Accion, DatosEdicion, DatosTabla, ItemLeyenda, NodoFacultad
from vistas.dialogos import (DialogoContrasena, DialogoEdicionSesion, DialogoEstrategia, DialogoLista,
                             DialogoRevision, avisar, avisar_error, preguntar)
from vistas.tabla_horario import TablaHorario
from vistas.tema import COLORES, ESTILO_BOTON, ESTILOS_CHIP, FUENTE, color_materia, limpiar


# MVP: la vista solo dibuja y reenvía eventos; toda decisión la toma PresentadorPanel
class PanelPrincipal(ttk.Frame, VistaPanel):
    def __init__(self, master, fabrica, navegador):
        super().__init__(master, style="Fondo.TFrame")
        self.vista_actual = tk.StringVar()
        self._crear_encabezado()
        cuerpo = ttk.Frame(self, style="Fondo.TFrame", padding=14)
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)
        self._crear_barra_lateral(cuerpo)
        self._crear_contenido(cuerpo)
        self.presentador = fabrica.panel(self, navegador)
        self.presentador.iniciar()

    def _crear_encabezado(self) -> None:
        barra = ttk.Frame(self, style="Encabezado.TFrame", padding=(20, 10))
        barra.pack(fill="x")
        ttk.Label(barra, text="ACADEMA", style="EncabezadoTitulo.TLabel").pack(side="left")
        ttk.Label(barra, text="Sistema automatizado de horarios académicos", style="EncabezadoTexto.TLabel").pack(
            side="left", padx=(14, 0), pady=(5, 0))
        ttk.Button(barra, text="Cerrar sesión", style="Encabezado.TButton",
                   command=lambda: self.presentador.cerrar_sesion()).pack(side="right")
        ttk.Button(barra, text="Contraseña", style="Encabezado.TButton",
                   command=lambda: self.presentador.cambiar_contrasena()).pack(side="right", padx=(0, 6))
        self.boton_notificaciones = ttk.Button(barra, text="Notificaciones", style="Encabezado.TButton",
                                               command=lambda: self.presentador.ver_notificaciones())
        self.boton_notificaciones.pack(side="right", padx=(0, 6))
        self.boton_gestion = ttk.Button(barra, text="Gestión académica", style="Encabezado.TButton",
                                        command=lambda: self.presentador.abrir_gestion())
        self.datos_usuario = ttk.Frame(barra, style="Encabezado.TFrame")
        self.datos_usuario.pack(side="right", padx=16)
        self.nombre_usuario = ttk.Label(self.datos_usuario, text="", style="EncabezadoNombre.TLabel")
        self.nombre_usuario.pack(anchor="e")
        self.detalle_usuario = ttk.Label(self.datos_usuario, text="", style="EncabezadoTexto.TLabel")
        self.detalle_usuario.pack(anchor="e")

    def _crear_barra_lateral(self, cuerpo) -> None:
        lateral = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=14)
        lateral.grid(row=0, column=0, sticky="ns", padx=(0, 14))
        ttk.Label(lateral, text="Facultades y carreras", style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(lateral, text="Seleccione una carrera para ver su horario", style="Suave.TLabel").pack(
            anchor="w", pady=(0, 8))
        self.arbol = ttk.Treeview(lateral, columns=("estado",), show="tree", selectmode="browse", height=10)
        self.arbol.column("#0", width=245, stretch=True)
        self.arbol.column("estado", width=82, anchor="e", stretch=False)
        self.arbol.pack(fill="both", expand=True)
        self.arbol.bind("<<TreeviewSelect>>", self._al_seleccionar_carrera)
        for estilo, (color, _fondo) in ESTILOS_CHIP.items():
            self.arbol.tag_configure(estilo, foreground=color)
        self.arbol.tag_configure("facultad", font=(FUENTE, 10, "bold"))
        self.conteo = ttk.Label(lateral, text="", style="Suave.TLabel", wraplength=290, justify="left")
        self.conteo.pack(anchor="w", pady=10)
        self.boton_todos = ttk.Button(lateral, text="Generar todos los horarios", style="Primario.TButton",
                                      command=lambda: self.presentador.ejecutar("generar_todos"))

    def _crear_contenido(self, cuerpo) -> None:
        area = ttk.Frame(cuerpo, style="Tarjeta.TFrame", padding=(20, 14))
        area.grid(row=0, column=1, sticky="nsew")
        area.columnconfigure(0, weight=1)
        area.rowconfigure(3, weight=1)

        cabecera = ttk.Frame(area, style="Blanco.TFrame")
        cabecera.grid(row=0, column=0, sticky="ew")
        cabecera.columnconfigure(0, weight=1)
        self.titulo = ttk.Label(cabecera, text="", style="Titulo.TLabel")
        self.titulo.grid(row=0, column=0, sticky="w")
        self.subtitulo = ttk.Label(cabecera, text="", style="Suave.TLabel")
        self.subtitulo.grid(row=1, column=0, sticky="w")
        self.acciones = ttk.Frame(cabecera, style="Blanco.TFrame")
        self.acciones.grid(row=0, column=1, rowspan=2, sticky="e")

        estado = ttk.Frame(area, style="Blanco.TFrame")
        estado.grid(row=1, column=0, sticky="ew", pady=(10, 8))
        estado.columnconfigure(1, weight=1)
        self.chip_estado = tk.Label(estado, text="", font=(FUENTE, 9, "bold"), padx=10, pady=3)
        self.chip_estado.grid(row=0, column=0, sticky="w")
        self.detalle_estado = ttk.Label(estado, text="", style="Texto.TLabel", wraplength=520, justify="left")
        self.detalle_estado.grid(row=0, column=1, sticky="w", padx=10)
        self.validacion = ttk.Frame(estado, style="Blanco.TFrame")
        self.validacion.grid(row=0, column=2, sticky="e")

        barra_vista = ttk.Frame(area, style="Blanco.TFrame")
        barra_vista.grid(row=2, column=0, sticky="ew", pady=(0, 8))
        ttk.Label(barra_vista, text="Ver horario de:", style="Seccion.TLabel").pack(side="left")
        self.selector = ttk.Combobox(barra_vista, textvariable=self.vista_actual, state="readonly", width=34)
        self.selector.pack(side="left", padx=8)
        self.selector.bind("<<ComboboxSelected>>",
                           lambda _e: self.presentador.seleccionar_vista(self.vista_actual.get()))
        self.extras = ttk.Frame(barra_vista, style="Blanco.TFrame")
        self.extras.pack(side="right")

        self.tabla = TablaHorario(area, lambda sesion_id: self.presentador.abrir_sesion(sesion_id))
        self.tabla.grid(row=3, column=0, sticky="nsew")
        self.resumen = ttk.Label(area, text="", style="Suave.TLabel")
        self.resumen.grid(row=4, column=0, sticky="w", pady=(6, 0))
        self.leyenda = ttk.Frame(area, style="Blanco.TFrame")
        self.leyenda.grid(row=5, column=0, sticky="ew", pady=(8, 0))

    def _al_seleccionar_carrera(self, _evento=None) -> None:
        seleccion = self.arbol.selection()
        if not seleccion:
            return
        if seleccion[0].startswith("fac:"):
            hijos = self.arbol.get_children(seleccion[0])
            if hijos:
                self.arbol.selection_set(hijos[0])
            return
        self.presentador.seleccionar_carrera(seleccion[0])

    def _botones(self, contenedor, acciones: list[Accion]) -> None:
        limpiar(contenedor)
        for accion in acciones:
            ttk.Button(contenedor, text=accion.texto, style=ESTILO_BOTON.get(accion.estilo, "Secundario.TButton"),
                       command=lambda clave=accion.clave: self.presentador.ejecutar(clave)).pack(side="left",
                                                                                                padx=(8, 0))

    def mostrar_usuario(self, nombre: str, detalle: str, puede_gestionar: bool, puede_generar: bool) -> None:
        self.nombre_usuario.config(text=nombre)
        self.detalle_usuario.config(text=detalle)
        if puede_gestionar:
            self.boton_gestion.pack(side="right", padx=(0, 6), before=self.boton_notificaciones)
        if puede_generar:
            self.boton_todos.pack(fill="x")

    def mostrar_arbol(self, facultades: list[NodoFacultad], resumen: str) -> None:
        seleccion = self.arbol.selection()
        self.arbol.delete(*self.arbol.get_children())
        for facultad in facultades:
            nodo = f"fac:{facultad.id}"
            self.arbol.insert("", "end", iid=nodo, text=facultad.nombre, open=True, tags=("facultad",))
            for carrera in facultad.carreras:
                self.arbol.insert(nodo, "end", iid=carrera.id, text=carrera.nombre, values=(carrera.estado,),
                                  tags=(carrera.estilo,))
        if seleccion and self.arbol.exists(seleccion[0]):
            self.seleccionar_carrera(seleccion[0])
        self.conteo.config(text=resumen)

    def seleccionar_carrera(self, carrera_id: str) -> None:
        if self.arbol.exists(carrera_id) and self.arbol.selection() != (carrera_id,):
            self.arbol.selection_set(carrera_id)
            self.arbol.see(carrera_id)

    def mostrar_carrera(self, titulo: str, subtitulo: str) -> None:
        self.titulo.config(text=titulo)
        self.subtitulo.config(text=subtitulo)

    def mostrar_estado(self, etiqueta: str, estilo: str, detalle: str) -> None:
        color, fondo = ESTILOS_CHIP.get(estilo, ESTILOS_CHIP["sin_generar"])
        self.chip_estado.config(text=etiqueta, fg=color, bg=fondo)
        self.detalle_estado.config(text=detalle)

    def mostrar_acciones(self, acciones: list[Accion], extras: list[Accion]) -> None:
        self._botones(self.acciones, acciones)
        self._botones(self.extras, extras)

    def mostrar_validacion(self, texto: str, estilo: str, con_detalle: bool) -> None:
        limpiar(self.validacion)
        if not texto:
            return
        color, fondo = ESTILOS_CHIP.get(estilo, ESTILOS_CHIP["ok"])
        tk.Label(self.validacion, text=texto, fg=color, bg=fondo, font=(FUENTE, 9, "bold"), padx=10, pady=3).pack(
            side="left")
        if con_detalle:
            ttk.Button(self.validacion, text="Ver detalle", style="Secundario.TButton",
                       command=lambda: self.presentador.ver_conflictos()).pack(side="left", padx=(8, 0))

    def mostrar_vistas(self, opciones: list[str], seleccion: str) -> None:
        self.selector.config(values=opciones, state="readonly" if opciones else "disabled")
        self.vista_actual.set(seleccion)

    def mostrar_tabla(self, datos: DatosTabla, resumen: str) -> None:
        self.tabla.mostrar(datos)
        self.resumen.config(text=resumen)

    def mostrar_mensaje(self, mensaje: str) -> None:
        self.tabla.mostrar_mensaje(mensaje)
        self.resumen.config(text="")

    def mostrar_leyenda(self, items: list[ItemLeyenda]) -> None:
        limpiar(self.leyenda)
        for columna, item in enumerate(items):
            self.leyenda.columnconfigure(columna, weight=1, uniform="materia")
            marco = ttk.Frame(self.leyenda, style="Blanco.TFrame")
            marco.grid(row=0, column=columna, sticky="nw", padx=(0, 10))
            fila = ttk.Frame(marco, style="Blanco.TFrame")
            fila.pack(anchor="w")
            tk.Frame(fila, bg=color_materia(item.color), width=12, height=12, highlightthickness=1,
                     highlightbackground=COLORES["borde"]).pack(side="left", padx=(0, 6))
            ttk.Label(fila, text=item.nombre, style="Seccion.TLabel").pack(side="left")
            ttk.Label(marco, text=item.detalle, style="Suave.TLabel").pack(anchor="w")
            if item.lineas:
                ttk.Label(marco, text="  ·  ".join(item.lineas), style="Suave.TLabel", wraplength=180).pack(anchor="w")

    def mostrar_notificaciones(self, pendientes: int) -> None:
        texto = f"Notificaciones ({pendientes})" if pendientes else "Notificaciones"
        self.boton_notificaciones.config(text=texto, style="Aviso.TButton" if pendientes else "Encabezado.TButton")

    def mostrar_error(self, titulo: str, mensaje: str) -> None:
        avisar_error(self, titulo, mensaje)

    def informar(self, titulo: str, mensaje: str) -> None:
        avisar(self, titulo, mensaje)

    def confirmar(self, titulo: str, mensaje: str) -> bool:
        return preguntar(self, titulo, mensaje)

    def elegir_estrategia(self, titulo: str, opciones: list[tuple[str, str]]) -> str | None:
        return DialogoEstrategia(self, titulo, opciones).esperar()

    def pedir_revision(self, titulo, mensaje, obligatoria, texto_boton, estilo, al_confirmar) -> None:
        DialogoRevision(self, titulo, mensaje, obligatoria, texto_boton, estilo, al_confirmar)

    def editar_sesion(self, datos: DatosEdicion, al_evaluar, al_guardar) -> None:
        DialogoEdicionSesion(self, datos, al_evaluar, al_guardar)

    def pedir_ruta_guardado(self, nombre: str, tipos: list[tuple[str, str]]) -> str | None:
        ruta = filedialog.asksaveasfilename(parent=self, title="Exportar horario", initialfile=nombre,
                                            defaultextension=tipos[0][1],
                                            filetypes=[(texto, f"*{extension}") for texto, extension in tipos])
        return ruta or None

    def mostrar_lista(self, titulo: str, columnas: list[tuple[str, int]], filas: list[list[str]]) -> None:
        DialogoLista(self, titulo, columnas, filas)

    def pedir_cambio_contrasena(self, al_confirmar) -> None:
        DialogoContrasena(self, al_confirmar)

    def ocupado(self, activo: bool) -> None:
        self.winfo_toplevel().config(cursor="watch" if activo else "")
        self.update_idletasks()
