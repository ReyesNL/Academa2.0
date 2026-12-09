from __future__ import annotations

from reglas.restricciones import Restriccion
from repositorios.interfaces import (PapeleraHorarios, RepositorioCatalogo, RepositorioEventos, RepositorioHorarios,
                                     RepositorioNotificaciones, RepositorioRestricciones, RepositorioUsuarios)


# Implementaciones en memoria de las interfaces; los datos se pierden al cerrar
class RepositorioCatalogoMemoria(RepositorioCatalogo):
    def __init__(self):
        self._catalogo = None

    def cargar(self):
        return self._catalogo

    def guardar(self, catalogo):
        self._catalogo = catalogo


class RepositorioHorariosMemoria(RepositorioHorarios, PapeleraHorarios):
    def __init__(self):
        self._horarios = {}

    def guardar(self, horario):
        self._horarios[horario.carrera.id] = horario

    def obtener(self, carrera_id):
        return self._horarios.get(carrera_id)

    def listar(self):
        return list(self._horarios.values())

    def eliminar(self, carrera_id):
        self._horarios.pop(carrera_id, None)


class RepositorioUsuariosMemoria(RepositorioUsuarios):
    def __init__(self):
        self._usuarios = {}

    def listar(self):
        return list(self._usuarios.values())

    def guardar(self, usuario):
        self._usuarios[usuario.id] = usuario

    def eliminar(self, usuario_id):
        self._usuarios.pop(usuario_id, None)


class RepositorioRestriccionesMemoria(RepositorioRestricciones):
    def __init__(self):
        self._configuracion = []

    def cargar(self, catalogo):
        return [Restriccion.desde_configuracion(datos, catalogo) for datos in self._configuracion]

    def guardar(self, restricciones):
        self._configuracion = [r.configuracion() for r in restricciones]


class RepositorioEventosMemoria(RepositorioEventos):
    def __init__(self):
        self._registros = []

    def registrar(self, registro):
        self._registros.append(registro)

    def listar(self, carrera_id=None):
        return [r for r in reversed(self._registros) if carrera_id is None or r.carrera_id == carrera_id]


class RepositorioNotificacionesMemoria(RepositorioNotificaciones):
    def __init__(self):
        self._notificaciones = []

    def agregar(self, notificacion):
        notificacion.id = notificacion.id or len(self._notificaciones) + 1
        self._notificaciones.append(notificacion)

    def listar(self, usuario_id):
        propias = [n for n in self._notificaciones if n.usuario_id == usuario_id]
        return sorted(propias, key=lambda n: (n.fecha, n.id), reverse=True)

    def marcar_leidas(self, usuario_id):
        for notificacion in self._notificaciones:
            if notificacion.usuario_id == usuario_id:
                notificacion.leida = True
