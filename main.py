from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from datos.semilla import crear_catalogo_demo, crear_restricciones_por_defecto, crear_usuarios_demo
from modelos.catalogo import CatalogoAcademico
from reglas.estrategias import DistribucionEquilibrada
from reglas.restricciones import ConjuntoRestricciones, RestriccionFranjaBloqueada
from repositorios.interfaces import (RepositorioCatalogo, RepositorioEventos, RepositorioHorarios,
                                     RepositorioNotificaciones, RepositorioRestricciones, RepositorioUsuarios)
from repositorios.memoria import (RepositorioCatalogoMemoria, RepositorioEventosMemoria, RepositorioHorariosMemoria,
                                  RepositorioNotificacionesMemoria, RepositorioRestriccionesMemoria,
                                  RepositorioUsuariosMemoria)
from repositorios.sqlite import (BaseDatosSQLite, RepositorioCatalogoSQLite, RepositorioEventosSQLite,
                                 RepositorioHorariosSQLite, RepositorioNotificacionesSQLite,
                                 RepositorioRestriccionesSQLite, RepositorioUsuariosSQLite)
from servicios.autenticacion import ServicioAutenticacion
from servicios.catalogo import ServicioCatalogo
from servicios.exportacion import ExportadorCSV, ExportadorHTML, ServicioExportacion
from servicios.fachada import FachadaAcadema, ServiciosGestion
from servicios.generador import GeneradorHorarios
from servicios.gestor_horarios import GestorHorarios, ProxyGestorHorarios
from servicios.observadores import Bitacora, CentroNotificaciones
from servicios.restricciones import ServicioRestricciones
from servicios.usuarios import (CreadorAdministrador, CreadorConsulta, CreadorDirector, CreadorDocente,
                                RegistroCreadores, ServicioUsuarios)
from servicios.validador import ValidadorHorarios

RUTA_BD = Path(__file__).resolve().parent / "datos" / "academa.db"


@dataclass
class Repositorios:
    catalogo: RepositorioCatalogo
    restricciones: RepositorioRestricciones
    eventos: RepositorioEventos
    notificaciones: RepositorioNotificaciones
    crear_usuarios: Callable[[RegistroCreadores], RepositorioUsuarios]
    crear_horarios: Callable[[CatalogoAcademico], RepositorioHorarios]


def repositorios_sqlite(ruta: str | Path = RUTA_BD) -> Repositorios:
    bd = BaseDatosSQLite(ruta)
    return Repositorios(RepositorioCatalogoSQLite(bd), RepositorioRestriccionesSQLite(bd), RepositorioEventosSQLite(bd),
                        RepositorioNotificacionesSQLite(bd),
                        lambda creadores: RepositorioUsuariosSQLite(bd, creadores.reconstruir),
                        lambda catalogo: RepositorioHorariosSQLite(bd, catalogo))


# Repositorios en memoria: los usan las pruebas para no tocar la base de datos
def repositorios_memoria() -> Repositorios:
    return Repositorios(RepositorioCatalogoMemoria(), RepositorioRestriccionesMemoria(), RepositorioEventosMemoria(),
                        RepositorioNotificacionesMemoria(), lambda _creadores: RepositorioUsuariosMemoria(),
                        lambda _catalogo: RepositorioHorariosMemoria())


# Raíz de composición: aquí se crean los objetos concretos y se inyectan unos en otros
def construir_aplicacion(repos: Repositorios) -> FachadaAcadema:
    catalogo = repos.catalogo.cargar()
    if catalogo is None:
        catalogo = crear_catalogo_demo()
        repos.catalogo.guardar(catalogo)

    # Los creadores de directores y docentes usan el catálogo para recuperar
    # las referencias académicas al reconstruir usuarios guardados.
    creadores = RegistroCreadores([CreadorAdministrador(), CreadorDirector(catalogo), CreadorDocente(catalogo),
                                   CreadorConsulta()])
    usuarios = repos.crear_usuarios(creadores)
    servicio_usuarios = ServicioUsuarios(usuarios, creadores)
    if not usuarios.listar():
        crear_usuarios_demo(servicio_usuarios)

    restricciones = repos.restricciones.cargar(catalogo)
    if not restricciones:
        restricciones = crear_restricciones_por_defecto(catalogo)
        repos.restricciones.guardar(restricciones)
    academicas = ConjuntoRestricciones("Reglas académicas",
                                       [r for r in restricciones if not isinstance(r, RestriccionFranjaBloqueada)])
    especificas = ConjuntoRestricciones("Restricciones de carrera",
                                        [r for r in restricciones if isinstance(r, RestriccionFranjaBloqueada)])
    reglas = ConjuntoRestricciones("Reglas institucionales", [academicas, especificas])

    horarios = repos.crear_horarios(catalogo)
    validador = ValidadorHorarios(reglas)
    gestor = GestorHorarios(catalogo, GeneradorHorarios(catalogo, reglas, DistribucionEquilibrada()), validador,
                            horarios)
    bitacora = Bitacora(repos.eventos)
    notificaciones = CentroNotificaciones(usuarios, repos.notificaciones)
    gestor.suscribir(bitacora)
    gestor.suscribir(notificaciones)

    gestion = ServiciosGestion(ServicioCatalogo(catalogo, repos.catalogo, horarios, usuarios), servicio_usuarios,
                               ServicioRestricciones(reglas, repos.restricciones, especificas))
    return FachadaAcadema(catalogo, ServicioAutenticacion(usuarios), ProxyGestorHorarios(gestor),
                          ServicioExportacion([ExportadorCSV(), ExportadorHTML()]), bitacora, notificaciones,
                          gestion, lambda: len(validador.reglas_activas))


def _activar_alta_resolucion() -> None:
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main() -> None:
    from presentadores.fabrica import FabricaPresentadores
    from vistas.app import VentanaPrincipal
    _activar_alta_resolucion()
    fachada = construir_aplicacion(repositorios_sqlite())
    VentanaPrincipal(FabricaPresentadores(fachada)).mainloop()


if __name__ == "__main__":
    main()
