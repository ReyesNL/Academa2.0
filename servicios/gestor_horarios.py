from __future__ import annotations

import random
from abc import ABC, abstractmethod
from dataclasses import dataclass

from modelos.academico import Carrera, Docente
from modelos.catalogo import CatalogoAcademico
from modelos.espacios import Aula
from modelos.horario import Conflicto, Horario, SesionClase
from modelos.tiempo import FranjaHoraria
from modelos.usuarios import Usuario
from reglas.estrategias import EstrategiaDistribucion
from repositorios.interfaces import PapeleraHorarios, RepositorioHorarios
from servicios.comandos import ComandoModificarSesion, HistorialComandos
from servicios.eventos import Evento, Notificador, TipoEvento
from servicios.generador import GeneracionFallida, GeneradorHorarios
from servicios.validador import ValidadorHorarios


@dataclass
class OpcionesEdicion:
    franjas: list[FranjaHoraria]
    aulas: list[Aula]
    docentes: list[Docente]


class ServicioHorarios(ABC):
    @abstractmethod
    def carreras_visibles(self, usuario: Usuario) -> list[Carrera]: ...

    @abstractmethod
    def horario_de(self, carrera: Carrera) -> Horario | None: ...

    @abstractmethod
    def conflictos(self, horario: Horario) -> list[Conflicto]: ...

    @abstractmethod
    def generar(self, usuario: Usuario, carrera: Carrera, regenerar: bool = False,
                estrategia: EstrategiaDistribucion | None = None) -> Horario: ...

    @abstractmethod
    def generar_todos(self, usuario: Usuario, estrategia: EstrategiaDistribucion | None = None) -> list[Horario]: ...

    @abstractmethod
    def opciones_edicion(self, horario: Horario, sesion_id: int) -> OpcionesEdicion: ...

    @abstractmethod
    def evaluar_cambio(self, horario: Horario, sesion_id: int, franja: FranjaHoraria, aula: Aula,
                       docente: Docente) -> list[tuple[bool, str]]: ...

    @abstractmethod
    def modificar_sesion(self, usuario: Usuario, horario: Horario, sesion_id: int, franja: FranjaHoraria,
                         aula: Aula, docente: Docente) -> None: ...

    @abstractmethod
    def puede_deshacer(self, horario: Horario) -> bool: ...

    @abstractmethod
    def deshacer(self, usuario: Usuario, horario: Horario) -> str: ...

    @abstractmethod
    def enviar_a_revision(self, usuario: Usuario, horario: Horario) -> None: ...

    @abstractmethod
    def aprobar(self, usuario: Usuario, horario: Horario, observacion: str = "") -> None: ...

    @abstractmethod
    def rechazar(self, usuario: Usuario, horario: Horario, observacion: str) -> None: ...

    @abstractmethod
    def nueva_version(self, usuario: Usuario, horario: Horario) -> Horario: ...

    @abstractmethod
    def descartar(self, usuario: Usuario, carrera: Carrera) -> None: ...


class GestorHorarios(ServicioHorarios, Notificador):
    def __init__(self, catalogo: CatalogoAcademico, generador: GeneradorHorarios, validador: ValidadorHorarios,
                 repositorio: RepositorioHorarios):
        Notificador.__init__(self)
        self.catalogo = catalogo
        self.generador = generador
        self.validador = validador
        self.repositorio = repositorio
        self.__historiales: dict[str, HistorialComandos] = {}

    def carreras_visibles(self, usuario):
        return [c for c in self.catalogo.carreras if usuario.puede_ver(c)]

    def horario_de(self, carrera):
        return self.repositorio.obtener(carrera.id)

    def conflictos(self, horario):
        return self.validador.detectar_conflictos(horario, self._sesiones_de_otras(horario.carrera))

    def generar(self, usuario, carrera, regenerar=False, estrategia=None):
        anterior = self.repositorio.obtener(carrera.id)
        version = anterior.version + 1 if anterior is not None else 1
        semilla = random.randrange(1_000_000) if regenerar else None
        horario = self.generador.generar_propuesta(carrera, self._sesiones_de_otras(carrera), semilla,
                                                   estrategia, version)
        self.repositorio.guardar(horario)
        self._historial(carrera).limpiar()
        self.notificar(Evento(TipoEvento.GENERADO, carrera, usuario.nombre,
                              f"versión {version}, distribución {horario.estrategia.lower()}"))
        return horario

    def generar_todos(self, usuario, estrategia=None):
        generados, errores = [], []
        for carrera in self.carreras_visibles(usuario):
            try:
                generados.append(self.generar(usuario, carrera, estrategia=estrategia))
            except GeneracionFallida as error:
                errores.append(str(error))
        if errores:
            raise GeneracionFallida("\n\n".join(errores))
        return generados

    def opciones_edicion(self, horario, sesion_id):
        sesion = horario.buscar_sesion(sesion_id)
        facultad = horario.carrera.facultad
        aulas = [a for a in self.catalogo.aulas_de(facultad)
                 if a.cumple_requisitos(sesion.curso.numero_estudiantes, sesion.especialidad_requerida)]
        docentes = [d for d in self.catalogo.docentes_de(facultad) if d.puede_dictar(sesion.materia)]
        return OpcionesEdicion(self.catalogo.franjas, aulas or [sesion.aula], docentes or [sesion.docente])

    def evaluar_cambio(self, horario, sesion_id, franja, aula, docente):
        original = horario.buscar_sesion(sesion_id)
        propuesta = original.clonar()
        propuesta.reasignar(franja, aula, docente)
        contexto = [s for s in horario if s is not original] + [propuesta] + self._sesiones_de_otras(horario.carrera)
        return [(r.es_obligatoria, texto) for r, texto in self.validador.evaluar_sesion(propuesta, contexto)]

    def modificar_sesion(self, usuario, horario, sesion_id, franja, aula, docente):
        comando = ComandoModificarSesion(horario, horario.buscar_sesion(sesion_id), franja, aula, docente)
        self._historial(horario.carrera).ejecutar(comando)
        self.repositorio.guardar(horario)
        self.notificar(Evento(TipoEvento.MODIFICADO, horario.carrera, usuario.nombre, comando.descripcion))

    def puede_deshacer(self, horario):
        return horario.editable and self._historial(horario.carrera).puede_deshacer

    def deshacer(self, usuario, horario):
        comando = self._historial(horario.carrera).deshacer()
        if comando is None:
            raise ValueError("No hay cambios para deshacer")
        self.repositorio.guardar(horario)
        self.notificar(Evento(TipoEvento.MODIFICADO, horario.carrera, usuario.nombre,
                              f"se deshizo: {comando.descripcion}"))
        return comando.descripcion

    def enviar_a_revision(self, usuario, horario):
        self._exigir_sin_errores(horario, "enviar a aprobación")
        horario.enviar_a_revision()
        self.repositorio.guardar(horario)
        self.notificar(Evento(TipoEvento.ENVIADO, horario.carrera, usuario.nombre, f"versión {horario.version}"))

    def aprobar(self, usuario, horario, observacion=""):
        self._exigir_sin_errores(horario, "aprobar")
        horario.aprobar(usuario.nombre, observacion)
        self.repositorio.guardar(horario)
        self._historial(horario.carrera).limpiar()
        self.notificar(Evento(TipoEvento.APROBADO, horario.carrera, usuario.nombre, f"versión {horario.version}"))

    def rechazar(self, usuario, horario, observacion):
        horario.rechazar(usuario.nombre, observacion)
        self.repositorio.guardar(horario)
        self.notificar(Evento(TipoEvento.RECHAZADO, horario.carrera, usuario.nombre, observacion.strip()))

    def nueva_version(self, usuario, horario):
        if not horario.estado.es_final:
            raise ValueError("Solo se crea una nueva versión a partir de un horario aprobado")
        nuevo = horario.clonar()
        self.repositorio.guardar(nuevo)
        self._historial(horario.carrera).limpiar()
        self.notificar(Evento(TipoEvento.NUEVA_VERSION, horario.carrera, usuario.nombre,
                              f"versión {nuevo.version} creada a partir de la versión {horario.version}"))
        return nuevo

    def descartar(self, usuario, carrera):
        horario = self.repositorio.obtener(carrera.id)
        if horario is None:
            return
        if not isinstance(self.repositorio, PapeleraHorarios):
            raise TypeError("El repositorio configurado no permite eliminar horarios")
        self.repositorio.eliminar(carrera.id)
        self._historial(carrera).limpiar()
        self.notificar(Evento(TipoEvento.DESCARTADO, carrera, usuario.nombre, f"versión {horario.version}"))

    def _exigir_sin_errores(self, horario: Horario, accion: str) -> None:
        graves = [c for c in self.conflictos(horario) if c.es_grave]
        if graves:
            raise ValueError(f"No se puede {accion}: el horario tiene {len(graves)} conflicto(s) sin resolver")

    def _historial(self, carrera: Carrera) -> HistorialComandos:
        return self.__historiales.setdefault(carrera.id, HistorialComandos())

    def _sesiones_de_otras(self, carrera: Carrera) -> list[SesionClase]:
        return [s for h in self.repositorio.listar() if h.carrera != carrera for s in h]


# Patrón Proxy (de protección): revisa los permisos del usuario antes de delegar al gestor real
class ProxyGestorHorarios(ServicioHorarios):
    def __init__(self, servicio: ServicioHorarios):
        self.__servicio = servicio

    @staticmethod
    def _exigir(permitido: bool, mensaje: str) -> None:
        if not permitido:
            raise PermissionError(mensaje)

    def carreras_visibles(self, usuario):
        return self.__servicio.carreras_visibles(usuario)

    def horario_de(self, carrera):
        return self.__servicio.horario_de(carrera)

    def conflictos(self, horario):
        return self.__servicio.conflictos(horario)

    def generar(self, usuario, carrera, regenerar=False, estrategia=None):
        self._exigir(usuario.puede_generar(), "Solo el administrador puede generar horarios")
        return self.__servicio.generar(usuario, carrera, regenerar, estrategia)

    def generar_todos(self, usuario, estrategia=None):
        self._exigir(usuario.puede_generar(), "Solo el administrador puede generar horarios")
        return self.__servicio.generar_todos(usuario, estrategia)

    def opciones_edicion(self, horario, sesion_id):
        return self.__servicio.opciones_edicion(horario, sesion_id)

    def evaluar_cambio(self, horario, sesion_id, franja, aula, docente):
        return self.__servicio.evaluar_cambio(horario, sesion_id, franja, aula, docente)

    def modificar_sesion(self, usuario, horario, sesion_id, franja, aula, docente):
        self._exigir(usuario.puede_modificar(horario), f"{usuario.nombre} no puede modificar este horario")
        self.__servicio.modificar_sesion(usuario, horario, sesion_id, franja, aula, docente)

    def puede_deshacer(self, horario):
        return self.__servicio.puede_deshacer(horario)

    def deshacer(self, usuario, horario):
        self._exigir(usuario.puede_modificar(horario), f"{usuario.nombre} no puede modificar este horario")
        return self.__servicio.deshacer(usuario, horario)

    def enviar_a_revision(self, usuario, horario):
        self._exigir(usuario.puede_generar(), "Solo el administrador envía horarios a aprobación")
        self.__servicio.enviar_a_revision(usuario, horario)

    def aprobar(self, usuario, horario, observacion=""):
        self._exigir(usuario.puede_aprobar(horario),
                     f"{usuario.nombre} no puede aprobar el horario de {horario.carrera.nombre}")
        self.__servicio.aprobar(usuario, horario, observacion)

    def rechazar(self, usuario, horario, observacion):
        self._exigir(usuario.puede_aprobar(horario),
                     f"{usuario.nombre} no puede rechazar el horario de {horario.carrera.nombre}")
        self.__servicio.rechazar(usuario, horario, observacion)

    def nueva_version(self, usuario, horario):
        self._exigir(usuario.puede_generar(), "Solo el administrador crea nuevas versiones")
        return self.__servicio.nueva_version(usuario, horario)

    def descartar(self, usuario, carrera):
        self._exigir(usuario.puede_generar(), "Solo el administrador puede descartar horarios")
        self.__servicio.descartar(usuario, carrera)
