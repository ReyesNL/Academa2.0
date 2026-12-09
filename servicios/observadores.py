from __future__ import annotations

from modelos.registros import Notificacion, RegistroBitacora
from modelos.usuarios import Usuario
from repositorios.interfaces import RepositorioEventos, RepositorioNotificaciones, RepositorioUsuarios
from servicios.eventos import Evento, Observador


# Observador concreto: guarda cada evento en el historial
class Bitacora(Observador):
    def __init__(self, repositorio: RepositorioEventos):
        self.repositorio = repositorio

    def actualizar(self, evento: Evento) -> None:
        self.repositorio.registrar(RegistroBitacora(evento.fecha, evento.tipo.value, evento.carrera.id,
                                                    evento.usuario, evento.detalle))

    def historial(self, carrera_id: str | None = None) -> list[RegistroBitacora]:
        return self.repositorio.listar(carrera_id)


class CentroNotificaciones(Observador):
    def __init__(self, usuarios: RepositorioUsuarios, notificaciones: RepositorioNotificaciones):
        self.usuarios = usuarios
        self.notificaciones = notificaciones

    def actualizar(self, evento: Evento) -> None:
        for usuario in self.usuarios.listar():
            if usuario.interesado_en(evento):
                self.notificaciones.agregar(Notificacion(0, usuario.id, evento.fecha, evento.mensaje))

    def de(self, usuario: Usuario) -> list[Notificacion]:
        return self.notificaciones.listar(usuario.id)

    def pendientes(self, usuario: Usuario) -> int:
        return sum(not n.leida for n in self.de(usuario))

    def marcar_leidas(self, usuario: Usuario) -> None:
        self.notificaciones.marcar_leidas(usuario.id)
