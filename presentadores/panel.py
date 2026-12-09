from __future__ import annotations

from typing import Callable

from modelos.academico import Carrera
from modelos.estados import TransicionInvalida
from modelos.horario import Horario, SesionClase
from modelos.tiempo import Dia
from presentadores.contratos import Navegador, VistaPanel
from presentadores.modelos_vista import (Accion, CeldaSesion, DatosEdicion, DatosTabla, ItemLeyenda, NodoCarrera,
                                         NodoFacultad)
from servicios.autenticacion import CredencialesInvalidas
from servicios.fachada import FachadaAcadema
from servicios.generador import GeneracionFallida

ERRORES = (ValueError, PermissionError, TransicionInvalida, GeneracionFallida, CredencialesInvalidas, KeyError,
           OSError)
ESTADO_CORTO = {"BORRADOR": "En edición", "PENDIENTE": "Pendiente", "APROBADO": "Aprobado", "RECHAZADO": "Rechazado"}


def _fecha(valor) -> str:
    return valor.strftime("%d/%m/%Y %H:%M") if valor else "-"


class PresentadorPanel:
    def __init__(self, vista: VistaPanel, fachada: FachadaAcadema, navegador: Navegador):
        self.vista = vista
        self.fachada = fachada
        self.navegador = navegador
        self.carrera: Carrera | None = None
        self.horario: Horario | None = None
        self._vistas: dict[str, tuple[Callable[[SesionClase], bool], str, dict[str, str]]] = {}
        self._vista_actual = ""
        self._acciones = {
            "generar": lambda: self._generar(False), "regenerar": lambda: self._generar(True),
            "generar_todos": self._generar_todos, "enviar": self._enviar, "aprobar": lambda: self._revisar(True),
            "rechazar": lambda: self._revisar(False), "nueva_version": self._nueva_version,
            "descartar": self._descartar, "deshacer": self._deshacer, "exportar": self._exportar,
            "historial": self._historial,
        }

    @property
    def usuario(self):
        return self.fachada.usuario

    def iniciar(self) -> None:
        u = self.usuario
        self.vista.mostrar_usuario(u.nombre, f"{u.rol} · {u.alcance}", u.puede_gestionar_catalogo(), u.puede_generar())
        self._mostrar_arbol()
        self._actualizar_notificaciones()
        carreras = self.fachada.carreras_visibles()
        if carreras:
            self.seleccionar_carrera(carreras[0].id)
        else:
            self.vista.mostrar_mensaje("No tiene carreras asignadas.")

    def refrescar(self) -> None:
        self._mostrar_arbol()
        self._actualizar_notificaciones()
        if self.carrera is not None:
            self.carrera = self.fachada.catalogo.carrera(self.carrera.id)
        if self.carrera is not None:
            self._mostrar_carrera()

    def seleccionar_carrera(self, carrera_id: str) -> None:
        carrera = self.fachada.catalogo.carrera(carrera_id)
        if carrera is None or carrera is self.carrera:
            return
        self.carrera = carrera
        self._vista_actual = ""
        self.vista.seleccionar_carrera(carrera.id)
        self._mostrar_carrera()

    def seleccionar_vista(self, nombre: str) -> None:
        if nombre in self._vistas:
            self._vista_actual = nombre
            self._dibujar_tabla()

    def ejecutar(self, clave: str) -> None:
        self._acciones[clave]()

    def _mostrar_arbol(self) -> None:
        facultades: dict[str, NodoFacultad] = {}
        conteo: dict[str, int] = {}
        for carrera in self.fachada.carreras_visibles():
            horario = self.fachada.horario_de(carrera)
            if horario is None:
                estado, estilo = "Sin generar", "sin_generar"
            else:
                estado, estilo = ESTADO_CORTO.get(horario.estado.clave, horario.estado.etiqueta), horario.estado.clave.lower()
            nodo = facultades.setdefault(carrera.facultad.id, NodoFacultad(carrera.facultad.id, carrera.facultad.nombre))
            nodo.carreras.append(NodoCarrera(carrera.id, carrera.nombre, estado, estilo))
            conteo[estado] = conteo.get(estado, 0) + 1
        self.vista.mostrar_arbol(list(facultades.values()), "  ·  ".join(f"{e}: {n}" for e, n in conteo.items()))

    def _actualizar_notificaciones(self) -> None:
        self.vista.mostrar_notificaciones(self.fachada.notificaciones_pendientes())

    def _mostrar_carrera(self) -> None:
        carrera, usuario = self.carrera, self.usuario
        horario = self.fachada.horario_de(carrera)
        visible = horario is not None and usuario.puede_consultar(horario)
        self.horario = horario if visible else None

        niveles = ", ".join(str(n) for n in sorted({p.nivel for p in carrera.paralelos})) or "-"
        paralelos = " y ".join(sorted({p.nombre for p in carrera.paralelos})) or "sin paralelos"
        self.vista.mostrar_carrera(carrera.nombre,
                                   f"{carrera.facultad.nombre}  ·  Nivel {niveles}  ·  Paralelos {paralelos}")
        if horario is None:
            self.vista.mostrar_estado("SIN GENERAR", "sin_generar", "Todavía no existe una propuesta para esta carrera.")
        else:
            detalle = horario.describir_estado() if visible else self._motivo_oculto(horario)
            self.vista.mostrar_estado(horario.estado.etiqueta.upper(), horario.estado.clave.lower(), detalle)
        self.vista.mostrar_acciones(*self._calcular_acciones(horario))
        self._preparar_vistas()
        self._dibujar_tabla()
        self._mostrar_leyenda()
        self._mostrar_validacion()

    @staticmethod
    def _motivo_oculto(horario: Horario) -> str:
        if horario.estado.permite_revision:
            return "La propuesta está en revisión por el director de carrera."
        if horario.estado.permite_envio:
            return "El administrador está preparando o corrigiendo la propuesta."
        return "El horario todavía no está disponible para su consulta."

    def _calcular_acciones(self, horario: Horario | None) -> tuple[list[Accion], list[Accion]]:
        usuario = self.usuario
        principales, extras = [], []
        if usuario.puede_generar():
            if horario is None:
                principales.append(Accion("generar", "Generar horario", "primario"))
            else:
                if horario.estado.permite_envio:
                    principales.append(Accion("enviar", "Enviar a aprobación", "primario"))
                if horario.estado.es_final:
                    principales.append(Accion("nueva_version", "Crear nueva versión", "primario"))
                principales.append(Accion("regenerar", "Regenerar"))
                principales.append(Accion("descartar", "Descartar"))
        if horario is not None and usuario.puede_aprobar(horario):
            principales += [Accion("rechazar", "Rechazar", "peligro"), Accion("aprobar", "Aprobar horario", "exito")]
        if horario is not None and usuario.puede_modificar(horario) and self.fachada.puede_deshacer(horario):
            extras.append(Accion("deshacer", "Deshacer cambio"))
        if self.horario is not None:
            extras.append(Accion("historial", "Historial"))
        if horario is not None and usuario.puede_exportar(horario):
            extras.append(Accion("exportar", "Exportar", "primario"))
        return principales, extras

    def _preparar_vistas(self) -> None:
        self._vistas = {}
        horario = self.horario
        if horario is not None:
            carrera = horario.carrera
            varios_niveles = len({p.nivel for p in carrera.paralelos}) > 1
            for curso in sorted(carrera.paralelos, key=lambda p: (p.nivel, p.nombre)):
                etiqueta = f"Nivel {curso.nivel} · Paralelo {curso.nombre}" if varios_niveles else f"Paralelo {curso.nombre}"
                tutorias = {a.franja.id: f"Tutoría · {a.docente.nombre}" for a in self.fachada.catalogo.actividades
                            if getattr(a, "curso", None) == curso}
                self._vistas[etiqueta] = (curso.participa_en, "curso", tutorias)
            self._vistas["Todos los paralelos"] = (lambda s: True, "carrera", {})
            for docente in sorted({s.docente for s in horario}, key=lambda d: d.nombre):
                bloqueos = {f: "No disponible" for f in docente.disponibilidad.bloqueadas}
                bloqueos.update({a.franja.id: a.tipo.value for a in docente.actividades})
                self._vistas[f"Docente · {docente.nombre}"] = (docente.participa_en, "docente", bloqueos)
            for aula in sorted({s.aula for s in horario}, key=lambda a: (a.es_laboratorio, a.nombre)):
                bloqueos = {f: "No disponible" for f in aula.disponibilidad.bloqueadas}
                self._vistas[f"Espacio · {aula.nombre}"] = (aula.participa_en, "aula", bloqueos)
            for materia in carrera.materias:
                self._vistas[f"Materia · {materia.nombre}"] = (materia.participa_en, "materia", {})
        if self._vista_actual not in self._vistas:
            docente = self.usuario.docente_asociado
            preferida = f"Docente · {docente.nombre}" if docente is not None else ""
            self._vista_actual = preferida if preferida in self._vistas else next(iter(self._vistas), "")
        self.vista.mostrar_vistas(list(self._vistas), self._vista_actual)

    def _dibujar_tabla(self) -> None:
        if self.horario is None:
            self.vista.mostrar_mensaje(self._mensaje_vacio())
            return
        filtro, modo, bloqueos = self._vistas[self._vista_actual]
        franjas = self.fachada.franjas
        horas = sorted({(f.hora_inicio, f.hora_fin) for f in franjas})
        dias = list(Dia)
        datos = DatosTabla([d.value for d in dias], horas, editable=self.usuario.puede_modificar(self.horario))
        # El filtro de la vista selecciona las sesiones visibles antes
        # de ubicarlas en las celdas de la tabla semanal.
        sesiones = [s for s in self.horario if filtro(s)]
        for s in sesiones:
            clave = (horas.index((s.franja.hora_inicio, s.franja.hora_fin)), dias.index(s.franja.dia))
            titulo, detalle = self._texto_celda(s, modo)
            datos.celdas.setdefault(clave, []).append(CeldaSesion(s.id, titulo, detalle, self._color(s)))
        for franja in franjas:
            if franja.id in bloqueos:
                datos.bloqueadas[(horas.index((franja.hora_inicio, franja.hora_fin)), dias.index(franja.dia))] = bloqueos[franja.id]
        horas_semana = sum(s.franja.duracion_horas for s in sesiones)
        laboratorio = sum(s.requiere_laboratorio for s in sesiones)
        resumen = f"{len(sesiones)} sesiones  ·  {horas_semana} h semanales  ·  {laboratorio} en laboratorio"
        if datos.editable:
            resumen += "  ·  Doble clic en una clase para modificarla"
        self.vista.mostrar_tabla(datos, resumen)

    def _mensaje_vacio(self) -> str:
        horario = self.fachada.horario_de(self.carrera)
        if horario is None and self.usuario.puede_generar():
            return ("Aún no se ha generado el horario de esta carrera.\n"
                    "Presione «Generar horario» para crear una propuesta automática.")
        if horario is None:
            return "El administrador todavía no ha generado el horario de esta carrera."
        return self._motivo_oculto(horario)

    @staticmethod
    def _texto_celda(s: SesionClase, modo: str) -> tuple[str, str]:
        materia = f"{s.materia.nombre} (práctica)" if s.requiere_laboratorio else s.materia.nombre
        if modo == "curso":
            return materia, f"{s.docente.nombre}\n{s.aula.nombre}"
        if modo == "carrera":
            return f"{s.curso.nombre} · {materia}", f"{s.docente.nombre} · {s.aula.nombre}"
        if modo == "docente":
            return materia, f"Paralelo {s.curso.nombre} · {s.curso.carrera.id}\n{s.aula.nombre}"
        if modo == "aula":
            return materia, f"Paralelo {s.curso.nombre}\n{s.docente.nombre}"
        return f"Paralelo {s.curso.nombre}", f"{s.docente.nombre}\n{s.aula.nombre}"

    @staticmethod
    def _color(s: SesionClase) -> int:
        materias = s.materia.carrera.materias
        return materias.index(s.materia) if s.materia in materias else 0

    def _mostrar_leyenda(self) -> None:
        items = []
        for indice, materia in enumerate(self.carrera.materias):
            lineas = []
            if self.horario is not None:
                for curso in sorted(self.carrera.paralelos, key=lambda p: (p.nivel, p.nombre)):
                    sesiones = materia.consultar_horario(self.horario)
                    docentes = sorted({s.docente.nombre for s in sesiones if s.curso == curso})
                    if docentes:
                        lineas.append(f"{curso.nombre}: {', '.join(docentes)}")
            items.append(ItemLeyenda(materia.nombre, f"{materia.tipo.value} · {materia.sesiones_semanales} ses./sem.",
                                     lineas, indice))
        self.vista.mostrar_leyenda(items)

    def _mostrar_validacion(self) -> None:
        if self.horario is None:
            self.vista.mostrar_validacion("", "", False)
            return
        conflictos = self.fachada.conflictos(self.horario)
        graves = [c for c in conflictos if c.es_grave]
        if not conflictos:
            self.vista.mostrar_validacion(f"✓  SIN CONFLICTOS · {self.fachada.reglas_activas()} reglas", "ok", False)
        elif graves:
            self.vista.mostrar_validacion(f"✕  {len(graves)} CONFLICTO(S)", "error", True)
        else:
            self.vista.mostrar_validacion(f"!  {len(conflictos)} AVISO(S)", "aviso", True)

    def ver_conflictos(self) -> None:
        if self.horario is None:
            return
        filas = [["Error" if c.es_grave else "Aviso", c.tipo, c.descripcion] for c in self.fachada.conflictos(self.horario)]
        self.vista.mostrar_lista(f"Conflictos · {self.carrera.nombre}", [("Nivel", 70), ("Regla", 170), ("Detalle", 560)],
                                 filas)

    def _intentar(self, operacion: Callable[[], object], titulo_error: str) -> bool:
        self.vista.ocupado(True)
        try:
            operacion()
            return True
        except ERRORES as error:
            self.vista.mostrar_error(titulo_error, str(error))
            return False
        finally:
            self.vista.ocupado(False)
            self.refrescar()

    def _generar(self, regenerar: bool) -> None:
        horario = self.fachada.horario_de(self.carrera)
        if regenerar and horario is not None and not horario.estado.permite_edicion:
            if not self.vista.confirmar("Regenerar horario", f"El horario de {self.carrera.nombre} está "
                                        f"{horario.estado.etiqueta.lower()}. La nueva propuesta lo reemplazará y "
                                        "deberá aprobarse otra vez.\n\n¿Desea continuar?"):
                return
        estrategia = self.vista.elegir_estrategia(f"Generar horario de {self.carrera.nombre}", self.fachada.estrategias())
        if estrategia is not None:
            self._intentar(lambda: self.fachada.generar(self.carrera, regenerar, estrategia),
                           "No se pudo generar el horario")

    def _generar_todos(self) -> None:
        aprobados = [c.nombre for c in self.fachada.carreras_visibles()
                     if (h := self.fachada.horario_de(c)) is not None and h.estado.es_final]
        if aprobados and not self.vista.confirmar(
                "Generar todos los horarios", f"Ya están aprobados: {', '.join(aprobados)}.\nSi continúa, todos los "
                "horarios volverán a quedar en edición.\n\n¿Desea continuar?"):
            return
        estrategia = self.vista.elegir_estrategia("Generar todos los horarios", self.fachada.estrategias())
        if estrategia is not None:
            self._intentar(lambda: self.fachada.generar_todos(estrategia), "No se pudieron generar todos los horarios")

    def _enviar(self) -> None:
        horario = self.fachada.horario_de(self.carrera)
        if self._intentar(lambda: self.fachada.enviar_a_revision(horario), "No se pudo enviar a aprobación"):
            self.vista.informar("Enviado a aprobación", f"El director de carrera de {self.carrera.facultad.nombre} "
                                "recibió una notificación para revisar el horario.")

    def _revisar(self, aprobar: bool) -> None:
        horario = self.fachada.horario_de(self.carrera)

        def confirmar(observacion: str, contrasena: str) -> str | None:
            try:
                if aprobar:
                    self.fachada.aprobar(horario, observacion, contrasena)
                else:
                    self.fachada.rechazar(horario, observacion, contrasena)
            except ERRORES as error:
                return str(error)
            self.refrescar()
            return None

        if aprobar:
            self.vista.pedir_revision("Aprobar horario", f"Va a aprobar el horario de {self.carrera.nombre} "
                                      f"(versión {horario.version}, {len(horario)} sesiones). Una vez aprobado ya no "
                                      "se podrá modificar.", False, "Aprobar horario", "exito", confirmar)
        else:
            self.vista.pedir_revision("Rechazar horario", "Indique qué se debe corregir. El administrador recibirá "
                                      "el motivo y podrá ajustar o regenerar la propuesta.", True, "Rechazar horario",
                                      "peligro", confirmar)

    def _nueva_version(self) -> None:
        horario = self.fachada.horario_de(self.carrera)
        if self.vista.confirmar("Crear nueva versión", f"Se creará la versión {horario.version + 1} como copia de la "
                                "versión aprobada, para ajustarla y enviarla otra vez a aprobación.\n\n¿Continuar?"):
            self._intentar(lambda: self.fachada.nueva_version(horario), "No se pudo crear la nueva versión")

    def _descartar(self) -> None:
        if self.vista.confirmar("Descartar horario", f"Se eliminará la propuesta actual de {self.carrera.nombre}. "
                                "Podrá generar una nueva cuando quiera.\n\n¿Desea descartarla?"):
            self._intentar(lambda: self.fachada.descartar(self.carrera), "No se pudo descartar el horario")

    def _deshacer(self) -> None:
        horario = self.fachada.horario_de(self.carrera)
        self._intentar(lambda: self.fachada.deshacer(horario), "No se pudo deshacer el cambio")

    def _exportar(self) -> None:
        horario = self.fachada.horario_de(self.carrera)
        ruta = self.vista.pedir_ruta_guardado(f"Horario_{self.carrera.id}_v{horario.version}",
                                              self.fachada.formatos_exportacion)
        if not ruta:
            return
        try:
            archivo = self.fachada.exportar(horario, ruta)
        except ERRORES as error:
            self.vista.mostrar_error("No se pudo exportar", str(error))
            return
        self.vista.informar("Horario exportado", f"Se guardó el archivo:\n{archivo}")

    def _historial(self) -> None:
        filas = [[_fecha(r.fecha), r.tipo, r.usuario, r.detalle] for r in self.fachada.historial(self.carrera)]
        self.vista.mostrar_lista(f"Historial · {self.carrera.nombre}",
                                 [("Fecha", 130), ("Acción", 170), ("Usuario", 180), ("Detalle", 420)], filas)

    def abrir_sesion(self, sesion_id: int) -> None:
        horario = self.horario
        if horario is None or not self.usuario.puede_modificar(horario):
            return
        sesion = horario.buscar_sesion(sesion_id)
        opciones = self.fachada.opciones_edicion(horario, sesion_id)
        tipo = f"práctica en laboratorio de {sesion.especialidad_requerida}" if sesion.requiere_laboratorio else "teórica"
        datos = DatosEdicion(
            f"Modificar {sesion.materia.nombre}", f"Paralelo {sesion.curso.nombre} · sesión {tipo}",
            [(f.id, str(f)) for f in opciones.franjas],
            [(a.id, f"{a.nombre} · capacidad {a.capacidad}") for a in opciones.aulas],
            [(d.id, d.nombre) for d in opciones.docentes],
            sesion.franja.id, sesion.aula.id, sesion.docente.id)

        def guardar(franja: str, aula: str, docente: str) -> str | None:
            try:
                self.fachada.modificar_sesion(horario, sesion_id, franja, aula, docente)
            except ERRORES as error:
                return str(error)
            self.refrescar()
            return None

        self.vista.editar_sesion(datos, lambda f, a, d: self.fachada.evaluar_cambio(horario, sesion_id, f, a, d),
                                 guardar)

    def ver_notificaciones(self) -> None:
        filas = [["Nueva" if not n.leida else "", _fecha(n.fecha), n.mensaje] for n in self.fachada.notificaciones()]
        self.fachada.marcar_notificaciones_leidas()
        self._actualizar_notificaciones()
        self.vista.mostrar_lista("Notificaciones", [("", 60), ("Fecha", 130), ("Mensaje", 600)], filas)

    def cambiar_contrasena(self) -> None:
        def confirmar(actual: str, nueva: str, repetir: str) -> str | None:
            if nueva != repetir:
                return "La nueva contraseña no coincide con la confirmación"
            try:
                self.fachada.cambiar_contrasena(actual, nueva)
            except ERRORES as error:
                return str(error)
            return None

        self.vista.pedir_cambio_contrasena(confirmar)

    def abrir_gestion(self) -> None:
        if self.usuario.puede_gestionar_catalogo():
            self.navegador.abrir_gestion(self.refrescar)

    def cerrar_sesion(self) -> None:
        self.fachada.cerrar_sesion()
        self.navegador.mostrar_login()
