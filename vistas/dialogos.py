from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk
from typing import Callable

from presentadores.modelos_vista import Campo, DatosEdicion
from vistas.tema import COLORES, ESTILO_BOTON, ESTILOS_CHIP, FUENTE, centrar, limpiar


class DialogoBase(tk.Toplevel):
    def __init__(self, master, titulo: str, ancho_texto: int = 440):
        super().__init__(master)
        self.title(titulo)
        self.configure(bg=COLORES["tarjeta"])
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())
        self.ancho_texto = ancho_texto
        self.marco = ttk.Frame(self, style="Blanco.TFrame", padding=24)
        self.marco.pack(fill="both", expand=True)
        self.bind("<Escape>", lambda _e: self.destroy())

    def encabezado(self, titulo: str, mensaje: str = "") -> None:
        ttk.Label(self.marco, text=titulo, style="Titulo.TLabel").pack(anchor="w")
        if mensaje:
            ttk.Label(self.marco, text=mensaje, style="Texto.TLabel", wraplength=self.ancho_texto,
                      justify="left").pack(anchor="w", pady=(6, 14))

    def botones(self, texto: str, estilo: str, comando: Callable[[], None], cancelar: str = "Cancelar") -> None:
        fila = ttk.Frame(self.marco, style="Blanco.TFrame")
        fila.pack(fill="x", pady=(10, 0))
        ttk.Button(fila, text=texto, style=ESTILO_BOTON.get(estilo, estilo), command=comando).pack(side="right")
        if cancelar:
            ttk.Button(fila, text=cancelar, style="Secundario.TButton", command=self.destroy).pack(side="right",
                                                                                                   padx=(0, 8))

    def mostrar(self) -> None:
        centrar(self, self.master)
        self.grab_set()


def preguntar(padre, titulo: str, mensaje: str) -> bool:
    return messagebox.askyesno(titulo, mensaje, parent=padre)


def avisar_error(padre, titulo: str, mensaje: str) -> None:
    messagebox.showerror(titulo, mensaje, parent=padre)


def avisar(padre, titulo: str, mensaje: str) -> None:
    messagebox.showinfo(titulo, mensaje, parent=padre)


class DialogoRevision(DialogoBase):
    def __init__(self, master, titulo: str, mensaje: str, obligatoria: bool, texto_boton: str, estilo: str,
                 al_confirmar: Callable[[str, str], str | None]):
        super().__init__(master, titulo)
        self.obligatoria = obligatoria
        self.al_confirmar = al_confirmar
        self.encabezado(titulo, mensaje)
        ttk.Label(self.marco, text="Observación (obligatoria)" if obligatoria else "Observación (opcional)",
                  style="Seccion.TLabel").pack(anchor="w")
        self.observacion = tk.Text(self.marco, height=4, width=54, font=(FUENTE, 10), wrap="word", relief="solid",
                                   bd=1, highlightthickness=0)
        self.observacion.pack(fill="x", pady=(4, 14))
        ttk.Label(self.marco, text="Confirme con su contraseña", style="Seccion.TLabel").pack(anchor="w")
        self.contrasena = ttk.Entry(self.marco, show="•", width=32)
        self.contrasena.pack(anchor="w", pady=(4, 4))
        self.error = ttk.Label(self.marco, text="", style="Error.TLabel")
        self.error.pack(anchor="w")
        self.botones(texto_boton, estilo, self._confirmar)
        self.contrasena.bind("<Return>", lambda _e: self._confirmar())
        self.mostrar()
        (self.observacion if obligatoria else self.contrasena).focus_set()

    def _confirmar(self) -> None:
        observacion = self.observacion.get("1.0", "end").strip()
        if self.obligatoria and not observacion:
            self.error.config(text="Escriba el motivo del rechazo")
            return
        if not self.contrasena.get():
            self.error.config(text="Ingrese su contraseña para confirmar")
            return
        if error := self.al_confirmar(observacion, self.contrasena.get()):
            self.error.config(text=error)
            self.contrasena.delete(0, "end")
        else:
            self.destroy()


class DialogoEstrategia(DialogoBase):
    def __init__(self, master, titulo: str, opciones: list[tuple[str, str]]):
        super().__init__(master, titulo)
        self.resultado: str | None = None
        self.eleccion = tk.StringVar(value=opciones[0][0] if opciones else "")
        self.encabezado(titulo, "Elija cómo se distribuyen las clases en la semana. Todas las estrategias cumplen "
                                "las reglas obligatorias; cambian las preferencias de ubicación.")
        for nombre, descripcion in opciones:
            ttk.Radiobutton(self.marco, text=nombre, value=nombre, variable=self.eleccion).pack(anchor="w")
            ttk.Label(self.marco, text=descripcion, style="Suave.TLabel", wraplength=400).pack(anchor="w",
                                                                                               padx=(24, 0),
                                                                                               pady=(0, 8))
        self.botones("Generar", "primario", self._aceptar)
        self.mostrar()

    def _aceptar(self) -> None:
        self.resultado = self.eleccion.get()
        self.destroy()

    def esperar(self) -> str | None:
        self.wait_window()
        return self.resultado


class DialogoEdicionSesion(DialogoBase):
    def __init__(self, master, datos: DatosEdicion, al_evaluar: Callable[[str, str, str], list[tuple[bool, str]]],
                 al_guardar: Callable[[str, str, str], str | None]):
        super().__init__(master, datos.titulo, 470)
        self.al_evaluar = al_evaluar
        self.al_guardar = al_guardar
        self.encabezado(datos.titulo, f"{datos.subtitulo}. Los cambios se verifican con las reglas activas "
                                      "antes de guardarlos.")
        formulario = ttk.Frame(self.marco, style="Blanco.TFrame")
        formulario.pack(fill="x")
        self.selectores = {}
        for fila, (clave, etiqueta, opciones, actual) in enumerate([
                ("franja", "Día y hora", datos.franjas, datos.franja),
                ("aula", "Espacio", datos.aulas, datos.aula),
                ("docente", "Docente", datos.docentes, datos.docente)]):
            ttk.Label(formulario, text=etiqueta, style="Seccion.TLabel").grid(row=fila, column=0, sticky="w",
                                                                             pady=5, padx=(0, 12))
            textos = {texto: id for id, texto in opciones}
            variable = tk.StringVar(value=next((t for t, i in textos.items() if i == actual), ""))
            selector = ttk.Combobox(formulario, textvariable=variable, values=list(textos), state="readonly",
                                    width=40)
            selector.grid(row=fila, column=1, sticky="ew", pady=5)
            selector.bind("<<ComboboxSelected>>", lambda _e: self._evaluar())
            self.selectores[clave] = (variable, textos)

        ttk.Label(self.marco, text="Verificación", style="Seccion.TLabel").pack(anchor="w", pady=(14, 4))
        self.resultado = ttk.Frame(self.marco, style="Blanco.TFrame")
        self.resultado.pack(fill="x")
        self.error = ttk.Label(self.marco, text="", style="Error.TLabel", wraplength=440)
        self.error.pack(anchor="w", pady=(6, 0))
        self.botones("Guardar cambio", "primario", self._guardar)
        self._problemas: list[tuple[bool, str]] = []
        self._evaluar()
        self.mostrar()

    def _valores(self) -> tuple[str, str, str]:
        return tuple(textos.get(variable.get(), "") for variable, textos in self.selectores.values())

    def _evaluar(self) -> None:
        limpiar(self.resultado)
        self._problemas = self.al_evaluar(*self._valores())
        if not self._problemas:
            color, fondo = ESTILOS_CHIP["ok"]
            tk.Label(self.resultado, text="✓  El cambio cumple todas las reglas activas", fg=color, bg=fondo,
                     font=(FUENTE, 9, "bold"), padx=10, pady=4, anchor="w").pack(fill="x")
        for obligatoria, texto in self._problemas:
            color, fondo = ESTILOS_CHIP["error" if obligatoria else "aviso"]
            prefijo = "✕  " if obligatoria else "!  "
            tk.Label(self.resultado, text=prefijo + texto, fg=color, bg=fondo, font=(FUENTE, 9), padx=10, pady=4,
                     anchor="w", justify="left", wraplength=430).pack(fill="x", pady=(0, 2))

    def _guardar(self) -> None:
        if any(obligatoria for obligatoria, _ in self._problemas) and not preguntar(
                self, "Guardar con conflictos", "El cambio incumple reglas obligatorias. El horario no podrá "
                "enviarse a aprobación hasta corregirlo.\n\n¿Desea guardarlo de todos modos?"):
            return
        if error := self.al_guardar(*self._valores()):
            self.error.config(text=error)
        else:
            self.destroy()


class DialogoLista(DialogoBase):
    def __init__(self, master, titulo: str, columnas: list[tuple[str, int]], filas: list[list[str]]):
        super().__init__(master, titulo)
        self.resizable(True, True)
        ttk.Label(self.marco, text=titulo, style="Titulo.TLabel").pack(anchor="w", pady=(0, 10))
        if not filas:
            ttk.Label(self.marco, text="No hay registros para mostrar.", style="Suave.TLabel").pack(anchor="w")
        else:
            contenedor = ttk.Frame(self.marco, style="Tarjeta.TFrame", padding=1)
            contenedor.pack(fill="both", expand=True)
            ids = [f"c{i}" for i in range(len(columnas))]
            tabla = ttk.Treeview(contenedor, columns=ids, show="headings", height=min(max(len(filas), 4), 14))
            for id, (nombre, ancho) in zip(ids, columnas):
                tabla.heading(id, text=nombre, anchor="w")
                tabla.column(id, width=ancho, anchor="w", stretch=True)
            for fila in filas:
                tabla.insert("", "end", values=fila)
            barra = ttk.Scrollbar(contenedor, orient="vertical", command=tabla.yview)
            tabla.configure(yscrollcommand=barra.set)
            tabla.pack(side="left", fill="both", expand=True)
            barra.pack(side="right", fill="y")
        self.botones("Cerrar", "primario", self.destroy, cancelar="")
        self.mostrar()


class DialogoContrasena(DialogoBase):
    def __init__(self, master, al_confirmar: Callable[[str, str, str], str | None]):
        super().__init__(master, "Cambiar contraseña", 340)
        self.al_confirmar = al_confirmar
        self.encabezado("Cambiar contraseña", "La nueva contraseña debe tener al menos 6 caracteres.")
        self.campos = []
        for etiqueta in ("Contraseña actual", "Nueva contraseña", "Repita la nueva contraseña"):
            ttk.Label(self.marco, text=etiqueta, style="Seccion.TLabel").pack(anchor="w")
            campo = ttk.Entry(self.marco, show="•", width=34)
            campo.pack(fill="x", pady=(4, 10))
            self.campos.append(campo)
        self.error = ttk.Label(self.marco, text="", style="Error.TLabel", wraplength=320)
        self.error.pack(anchor="w")
        self.botones("Guardar", "primario", self._confirmar)
        self.campos[-1].bind("<Return>", lambda _e: self._confirmar())
        self.mostrar()
        self.campos[0].focus_set()

    def _confirmar(self) -> None:
        if error := self.al_confirmar(*(c.get() for c in self.campos)):
            self.error.config(text=error)
            return
        self.destroy()
        avisar(self.master, "Contraseña actualizada", "Su contraseña se cambió correctamente.")


class DialogoFormulario(DialogoBase):
    def __init__(self, master, titulo: str, campos: list[Campo], valores: dict,
                 al_guardar: Callable[[dict], str | None]):
        super().__init__(master, titulo)
        self.al_guardar = al_guardar
        ttk.Label(self.marco, text=titulo, style="Titulo.TLabel").pack(anchor="w", pady=(0, 12))
        formulario = ttk.Frame(self.marco, style="Blanco.TFrame")
        formulario.pack(fill="x")
        formulario.columnconfigure(1, weight=1)
        self.lectores: dict[str, Callable[[], object]] = {}
        fila = 0
        for campo in campos:
            ttk.Label(formulario, text=campo.etiqueta, style="Seccion.TLabel").grid(row=fila, column=0, sticky="nw",
                                                                                   pady=(8, 0), padx=(0, 14))
            widget = self._crear_widget(formulario, campo, valores.get(campo.nombre))
            widget.grid(row=fila, column=1, sticky="ew", pady=(4, 0))
            fila += 1
            if campo.ayuda:
                ttk.Label(formulario, text=campo.ayuda, style="Suave.TLabel").grid(row=fila, column=1, sticky="w")
                fila += 1
        self.error = ttk.Label(self.marco, text="", style="Error.TLabel", wraplength=420)
        self.error.pack(anchor="w", pady=(10, 0))
        self.botones("Guardar", "primario", self._guardar)
        self.mostrar()

    def _crear_widget(self, padre, campo: Campo, valor) -> tk.Widget:
        if campo.tipo == "opcion":
            variable = tk.StringVar(value=valor if valor in campo.opciones else
                                    (campo.opciones[0] if campo.opciones else ""))
            self.lectores[campo.nombre] = variable.get
            return ttk.Combobox(padre, textvariable=variable, values=campo.opciones, state="readonly", width=36)
        if campo.tipo == "multiple":
            marco = ttk.Frame(padre, style="Blanco.TFrame")
            lista = tk.Listbox(marco, selectmode="multiple", exportselection=False, height=min(len(campo.opciones), 6)
                               or 1, font=(FUENTE, 10), relief="solid", bd=1, highlightthickness=0,
                               selectbackground="#DCE8F5", selectforeground=COLORES["texto"], activestyle="none")
            for indice, opcion in enumerate(campo.opciones):
                lista.insert("end", opcion)
                if valor and opcion in valor:
                    lista.selection_set(indice)
            lista.pack(side="left", fill="both", expand=True)
            if len(campo.opciones) > 6:
                barra = ttk.Scrollbar(marco, orient="vertical", command=lista.yview)
                lista.configure(yscrollcommand=barra.set)
                barra.pack(side="right", fill="y")
            self.lectores[campo.nombre] = lambda: [lista.get(i) for i in lista.curselection()]
            return marco
        variable = tk.StringVar(value="" if valor is None else str(valor))
        self.lectores[campo.nombre] = lambda: variable.get().strip()
        return ttk.Entry(padre, textvariable=variable, width=38, show="•" if campo.tipo == "contrasena" else "")

    def _guardar(self) -> None:
        if error := self.al_guardar({nombre: leer() for nombre, leer in self.lectores.items()}):
            self.error.config(text=error)
        else:
            self.destroy()
