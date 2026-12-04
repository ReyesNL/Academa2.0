from __future__ import annotations

import json
from abc import ABC, abstractmethod
from typing import Iterable

from modelos.catalogo import CatalogoAcademico
from modelos.usuarios import (Administrador, Credencial, DirectorCarrera, Usuario, UsuarioConsulta,
                              UsuarioDocente)
from repositorios.interfaces import RepositorioUsuarios


# Patrón Factory Method: cada creador concreto decide qué tipo de usuario construir
class CreadorUsuarios(ABC):
    clave = ""
    rol = ""
    requiere = ""

    @abstractmethod
    def crear_usuario(self, id: str, nombre: str, nombre_usuario: str, email: str, credencial: Credencial,
                      extra: dict) -> Usuario: ...

    def construir(self, id: str, nombre: str, nombre_usuario: str, email: str, contrasena: str | Credencial,
                  extra: dict | None = None) -> Usuario:
        credencial = contrasena if isinstance(contrasena, Credencial) else Credencial.crear(contrasena)
        return self.crear_usuario(id, nombre, nombre_usuario, email, credencial, extra or {})


class CreadorAdministrador(CreadorUsuarios):
    clave, rol = Administrador.CLAVE, "Administrador"

    def crear_usuario(self, id, nombre, nombre_usuario, email, credencial, extra):
        return Administrador(id, nombre, nombre_usuario, email, credencial)


class CreadorDirector(CreadorUsuarios):
    clave, rol, requiere = DirectorCarrera.CLAVE, "Director de carrera", "facultad"

    def __init__(self, catalogo: CatalogoAcademico):
        self.catalogo = catalogo

    def crear_usuario(self, id, nombre, nombre_usuario, email, credencial, extra):
        facultad = self.catalogo.facultad(extra.get("facultad", ""))
        if facultad is None:
            raise ValueError("Seleccione la facultad que dirige")
        return DirectorCarrera(id, nombre, nombre_usuario, email, credencial, facultad)


class CreadorDocente(CreadorUsuarios):
    clave, rol, requiere = UsuarioDocente.CLAVE, "Docente", "docente"

    def __init__(self, catalogo: CatalogoAcademico):
        self.catalogo = catalogo

    def crear_usuario(self, id, nombre, nombre_usuario, email, credencial, extra):
        docente = self.catalogo.docente(extra.get("docente", ""))
        if docente is None:
            raise ValueError("Seleccione el docente al que pertenece la cuenta")
        return UsuarioDocente(id, nombre, nombre_usuario, email, credencial, docente)


class CreadorConsulta(CreadorUsuarios):
    clave, rol = UsuarioConsulta.CLAVE, "Estudiante"

    def crear_usuario(self, id, nombre, nombre_usuario, email, credencial, extra):
        return UsuarioConsulta(id, nombre, nombre_usuario, email, credencial)


class RegistroCreadores:
    def __init__(self, creadores: Iterable[CreadorUsuarios]):
        self.__creadores = {c.clave: c for c in creadores}

    def __getitem__(self, clave: str) -> CreadorUsuarios:
        return self.__creadores[clave]

    def __iter__(self):
        return iter(self.__creadores.values())

    def por_rol(self, rol: str) -> CreadorUsuarios:
        for creador in self.__creadores.values():
            if creador.rol == rol:
                return creador
        raise ValueError(f"Rol desconocido: {rol}")

    def reconstruir(self, fila: dict) -> Usuario:
        credencial = Credencial.desde_hex(fila["sal"], fila["hash"])
        return self[fila["rol"]].construir(fila["id"], fila["nombre"], fila["nombre_usuario"], fila["email"],
                                           credencial, json.loads(fila["extra"]))


class ServicioUsuarios:
    def __init__(self, repositorio: RepositorioUsuarios, creadores: RegistroCreadores):
        self.repositorio = repositorio
        self.creadores = creadores

    @property
    def roles(self) -> list[CreadorUsuarios]:
        return list(self.creadores)

    def listar(self) -> list[Usuario]:
        return self.repositorio.listar()

    def registrar(self, rol: str, nombre: str, nombre_usuario: str, email: str, contrasena: str,
                  extra: dict | None = None) -> Usuario:
        nombre_usuario = nombre_usuario.strip().lower()
        if any(u.nombre_usuario == nombre_usuario for u in self.listar()):
            raise ValueError(f"El usuario «{nombre_usuario}» ya existe")
        usuario = self.creadores.por_rol(rol).construir(self._nuevo_id(), nombre, nombre_usuario, email,
                                                        contrasena, extra)
        self.repositorio.guardar(usuario)
        return usuario

    def actualizar(self, usuario: Usuario, nombre: str, email: str) -> None:
        usuario.nombre = nombre
        usuario.email = email.strip()
        self.repositorio.guardar(usuario)

    def restablecer_contrasena(self, usuario: Usuario, nueva: str) -> None:
        usuario.restablecer_contrasena(nueva)
        self.repositorio.guardar(usuario)

    def eliminar(self, usuario: Usuario, actual: Usuario) -> None:
        if usuario == actual:
            raise ValueError("No puede eliminar su propia cuenta")
        if usuario.puede_gestionar_catalogo() and sum(u.puede_gestionar_catalogo() for u in self.listar()) <= 1:
            raise ValueError("Debe existir al menos un administrador")
        self.repositorio.eliminar(usuario.id)

    def _nuevo_id(self) -> str:
        numeros = [int(u.id[1:]) for u in self.listar() if u.id[1:].isdigit()]
        return f"U{max(numeros, default=0) + 1}"
