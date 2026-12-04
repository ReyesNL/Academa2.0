from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from modelos.academico import Carrera
from modelos.catalogo import CatalogoAcademico
from modelos.horario import Conflicto, Horario
from modelos.registros import Notificacion, RegistroBitacora
from modelos.tiempo import FranjaHoraria
from modelos.usuarios import Usuario
from reglas.estrategias import ESTRATEGIAS, buscar_estrategia
from servicios.autenticacion import CredencialesInvalidas, ServicioAutenticacion
from servicios.catalogo import ServicioCatalogo
from servicios.exportacion import ServicioExportacion
from servicios.gestor_horarios import OpcionesEdicion, ServicioHorarios
from servicios.observadores import Bitacora, CentroNotificaciones
from servicios.restricciones import ServicioRestricciones
from servicios.usuarios import ServicioUsuarios


@dataclass
class ServiciosGestion:
    catalogo: ServicioCatalogo
    usuarios: ServicioUsuarios
    restricciones: ServicioRestricciones


# Patrón Facade: los presentadores usan esta sola clase en lugar de todos los servicios
class FachadaAcadema:
    def __init__(self, catalogo: CatalogoAcademico, autenticacion: ServicioAutenticacion, horarios: ServicioHorarios,
                 exportacion: ServicioExportacion, bitacora: Bitacora, notificaciones: CentroNotificaciones,
                 gestion: ServiciosGestion, total_reglas):
        self.catalogo = catalogo
        self.__autenticacion = autenticacion
        self.__horarios = horarios
        self.__exportacion = exportacion
        self.__bitacora = bitacora
        self.__notificaciones = notificaciones
        self.__gestion = gestion
        self.__total_reglas = total_reglas

    @property
    def usuario(self) -> Usuario:
        usuario = self.__autenticacion.usuario_actual
        if usuario is None:
            raise PermissionError("No hay una sesión iniciada")
        return usuario

    def iniciar_sesion(self, nombre_usuario: str, contrasena: str) -> Usuario:
        return self.__autenticacion.iniciar_sesion(nombre_usuario, contrasena)

    def cerrar_sesion(self) -> None:
        self.__autenticacion.cerrar_sesion()

    def cambiar_contrasena(self, actual: str, nueva: str) -> None:
        self.__autenticacion.cambiar_contrasena(actual, nueva)

    def carreras_visibles(self) -> list[Carrera]:
        return self.__horarios.carreras_visibles(self.usuario)

    def horario_de(self, carrera: Carrera) -> Horario | None:
        return self.__horarios.horario_de(carrera)

    def conflictos(self, horario: Horario) -> list[Conflicto]:
        return self.__horarios.conflictos(horario)

    def reglas_activas(self) -> int:
        return self.__total_reglas()

    @property
    def franjas(self) -> list[FranjaHoraria]:
        return self.catalogo.franjas

    @staticmethod
    def estrategias() -> list[tuple[str, str]]:
        return [(e.nombre, e.descripcion) for e in ESTRATEGIAS]

    def generar(self, carrera: Carrera, regenerar: bool = False, estrategia: str | None = None) -> Horario:
        return self.__horarios.generar(self.usuario, carrera, regenerar, buscar_estrategia(estrategia))

    def generar_todos(self, estrategia: str | None = None) -> list[Horario]:
        return self.__horarios.generar_todos(self.usuario, buscar_estrategia(estrategia))

    def opciones_edicion(self, horario: Horario, sesion_id: int) -> OpcionesEdicion:
        return self.__horarios.opciones_edicion(horario, sesion_id)

    def evaluar_cambio(self, horario: Horario, sesion_id: int, franja_id: str, aula_id: str,
                       docente_id: str) -> list[tuple[bool, str]]:
        return self.__horarios.evaluar_cambio(horario, sesion_id, *self._recursos(franja_id, aula_id, docente_id))

    def modificar_sesion(self, horario: Horario, sesion_id: int, franja_id: str, aula_id: str, docente_id: str) -> None:
        self.__horarios.modificar_sesion(self.usuario, horario, sesion_id,
                                         *self._recursos(franja_id, aula_id, docente_id))

    def _recursos(self, franja_id: str, aula_id: str, docente_id: str):
        recursos = (self.catalogo.franja(franja_id), self.catalogo.aula(aula_id), self.catalogo.docente(docente_id))
        if None in recursos:
            raise ValueError("Seleccione una franja, un espacio y un docente válidos")
        return recursos

    def puede_deshacer(self, horario: Horario) -> bool:
        return self.__horarios.puede_deshacer(horario)

    def deshacer(self, horario: Horario) -> str:
        return self.__horarios.deshacer(self.usuario, horario)

    def enviar_a_revision(self, horario: Horario) -> None:
        self.__horarios.enviar_a_revision(self.usuario, horario)

    def aprobar(self, horario: Horario, observacion: str, contrasena: str) -> None:
        self._confirmar_identidad(contrasena)
        self.__horarios.aprobar(self.usuario, horario, observacion)

    def rechazar(self, horario: Horario, observacion: str, contrasena: str) -> None:
        self._confirmar_identidad(contrasena)
        self.__horarios.rechazar(self.usuario, horario, observacion)

    def _confirmar_identidad(self, contrasena: str) -> None:
        if not self.__autenticacion.confirmar_identidad(contrasena):
            raise CredencialesInvalidas("Contraseña incorrecta")

    def nueva_version(self, horario: Horario) -> Horario:
        return self.__horarios.nueva_version(self.usuario, horario)

    def descartar(self, carrera: Carrera) -> None:
        self.__horarios.descartar(self.usuario, carrera)

    @property
    def formatos_exportacion(self) -> list[tuple[str, str]]:
        return self.__exportacion.formatos

    def exportar(self, horario: Horario, ruta: str | Path) -> Path:
        if not self.usuario.puede_exportar(horario):
            raise PermissionError("Solo se exportan horarios aprobados que usted pueda consultar")
        formato = self.__exportacion.formato_de_extension(Path(ruta).suffix)
        return self.__exportacion.exportar(horario, formato, ruta)

    def notificaciones(self) -> list[Notificacion]:
        return self.__notificaciones.de(self.usuario)

    def notificaciones_pendientes(self) -> int:
        return self.__notificaciones.pendientes(self.usuario)

    def marcar_notificaciones_leidas(self) -> None:
        self.__notificaciones.marcar_leidas(self.usuario)

    def historial(self, carrera: Carrera) -> list[RegistroBitacora]:
        return self.__bitacora.historial(carrera.id)

    def gestion(self) -> ServiciosGestion:
        if not self.usuario.puede_gestionar_catalogo():
            raise PermissionError("Solo el administrador gestiona la información académica")
        return self.__gestion
