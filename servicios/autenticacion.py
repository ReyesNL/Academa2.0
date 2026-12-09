from __future__ import annotations

from modelos.usuarios import Usuario
from repositorios.interfaces import RepositorioUsuarios


class CredencialesInvalidas(Exception):
    pass


# Guarda el usuario que inició sesión para que el resto del sistema lo consulte
class ServicioAutenticacion:
    def __init__(self, usuarios: RepositorioUsuarios):
        self._usuarios = usuarios
        self._actual: Usuario | None = None

    @property
    def usuario_actual(self) -> Usuario | None:
        return self._actual

    def iniciar_sesion(self, nombre_usuario: str, contrasena: str) -> Usuario:
        nombre = nombre_usuario.strip().lower()
        usuario = next((u for u in self._usuarios.listar() if u.nombre_usuario == nombre), None)
        # Mismo mensaje para usuario o contraseña incorrectos: no se revela qué usuarios existen
        if usuario is None or not usuario.iniciar_sesion(contrasena):
            raise CredencialesInvalidas("Usuario o contraseña incorrectos")
        self._actual = usuario
        return usuario

    def cerrar_sesion(self) -> None:
        if self._actual is not None:
            self._actual.cerrar_sesion()
        self._actual = None

    def confirmar_identidad(self, contrasena: str) -> bool:
        return self._actual is not None and self._actual.verificar_contrasena(contrasena)

    def cambiar_contrasena(self, actual: str, nueva: str) -> None:
        if self._actual is None:
            raise PermissionError("No hay una sesión iniciada")
        self._actual.cambiar_contrasena(actual, nueva)
        self._usuarios.guardar(self._actual)
