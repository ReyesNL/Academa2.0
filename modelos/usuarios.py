from __future__ import annotations

import hashlib
import hmac
import re
import secrets
from abc import abstractmethod
from typing import TYPE_CHECKING

from modelos.base import Entidad
from modelos.estados import EstadoAprobado, EstadoBorrador

if TYPE_CHECKING:
    from modelos.academico import Carrera, Docente, Facultad
    from modelos.horario import Horario
    from servicios.eventos import Evento


class Credencial:
    ITERACIONES = 100_000

    def __init__(self, sal: bytes, hash_: bytes):
        self.__sal = sal
        self.__hash = hash_

    @classmethod
    def crear(cls, contrasena: str) -> Credencial:
        if len(contrasena) < 6:
            raise ValueError("La contraseña debe tener al menos 6 caracteres")
        sal = secrets.token_bytes(16)
        return cls(sal, cls._calcular(contrasena, sal))

    @classmethod
    def desde_hex(cls, sal: str, hash_: str) -> Credencial:
        return cls(bytes.fromhex(sal), bytes.fromhex(hash_))

    @staticmethod
    def _calcular(contrasena: str, sal: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", contrasena.encode("utf-8"), sal, Credencial.ITERACIONES)

    def verificar(self, contrasena: str) -> bool:
        return hmac.compare_digest(self._calcular(contrasena, self.__sal), self.__hash)

    def exportar(self) -> tuple[str, str]:
        return self.__sal.hex(), self.__hash.hex()


class Usuario(Entidad):
    CLAVE = ""

    def __init__(self, id: str, nombre: str, nombre_usuario: str, email: str, contrasena: str | Credencial):
        super().__init__(id, nombre)
        self.nombre_usuario = nombre_usuario
        self.email = email
        # Encapsulamiento: la contraseña solo existe como hash privado
        self.__credencial = contrasena if isinstance(contrasena, Credencial) else Credencial.crear(contrasena)
        self.__sesion_activa = False

    @property
    def nombre_usuario(self) -> str:
        return self.__nombre_usuario

    @nombre_usuario.setter
    def nombre_usuario(self, valor: str) -> None:
        valor = str(valor).strip().lower()
        if not re.fullmatch(r"[a-z0-9._-]{3,30}", valor):
            raise ValueError("El usuario debe tener de 3 a 30 caracteres: letras, números, punto o guion")
        self.__nombre_usuario = valor

    @property
    def credencial(self) -> Credencial:
        return self.__credencial

    @property
    def sesion_activa(self) -> bool:
        return self.__sesion_activa

    @property
    @abstractmethod
    def rol(self) -> str: ...

    @property
    @abstractmethod
    def alcance(self) -> str: ...

    @abstractmethod
    def puede_generar(self) -> bool: ...

    @abstractmethod
    def puede_ver(self, carrera: Carrera) -> bool: ...

    @abstractmethod
    def puede_aprobar(self, horario: Horario) -> bool: ...

    @abstractmethod
    def puede_modificar(self, horario: Horario) -> bool: ...

    @abstractmethod
    def interesado_en(self, evento: Evento) -> bool: ...

    def puede_consultar(self, horario: Horario) -> bool:
        return self.puede_ver(horario.carrera)

    def puede_exportar(self, horario: Horario) -> bool:
        return self.puede_consultar(horario) and horario.estado == EstadoAprobado()

    def puede_gestionar_catalogo(self) -> bool:
        return False

    @property
    def docente_asociado(self) -> Docente | None:
        return None

    def datos_extra(self) -> dict:
        return {}

    def verificar_contrasena(self, contrasena: str) -> bool:
        return self.__credencial.verificar(contrasena)

    def iniciar_sesion(self, contrasena: str) -> bool:
        self.__sesion_activa = self.verificar_contrasena(contrasena)
        return self.__sesion_activa

    def cerrar_sesion(self) -> None:
        self.__sesion_activa = False

    def cambiar_contrasena(self, actual: str, nueva: str) -> None:
        if not self.verificar_contrasena(actual):
            raise PermissionError("La contraseña actual no es correcta")
        self.__credencial = Credencial.crear(nueva)

    def restablecer_contrasena(self, nueva: str) -> None:
        self.__credencial = Credencial.crear(nueva)

    def describir(self) -> str:
        return f"{self.nombre} · {self.rol} · {self.alcance}"

    def __str__(self) -> str:
        return f"{self.nombre} ({self.rol})"


class Administrador(Usuario):
    CLAVE = "ADMINISTRADOR"

    @property
    def rol(self) -> str:
        return "Administrador"

    @property
    def alcance(self) -> str:
        return "Todas las facultades"

    def puede_generar(self) -> bool:
        return True

    def puede_ver(self, carrera: Carrera) -> bool:
        return True

    def puede_aprobar(self, horario: Horario) -> bool:
        return False

    # Mientras el director revisa, solo él puede tocar el horario
    def puede_modificar(self, horario: Horario) -> bool:
        return horario.estado.permite_edicion and not horario.estado.permite_revision

    def puede_gestionar_catalogo(self) -> bool:
        return True

    def interesado_en(self, evento: Evento) -> bool:
        return evento.tipo.name in ("APROBADO", "RECHAZADO")


class DirectorCarrera(Usuario):
    CLAVE = "DIRECTOR"

    def __init__(self, id: str, nombre: str, nombre_usuario: str, email: str, contrasena: str | Credencial,
                 facultad: Facultad):
        super().__init__(id, nombre, nombre_usuario, email, contrasena)
        self.facultad_asignada = facultad

    @property
    def rol(self) -> str:
        return "Director de carrera"

    @property
    def alcance(self) -> str:
        return self.facultad_asignada.nombre

    def puede_generar(self) -> bool:
        return False

    def puede_ver(self, carrera: Carrera) -> bool:
        return carrera.facultad == self.facultad_asignada

    def puede_consultar(self, horario: Horario) -> bool:
        return super().puede_consultar(horario) and horario.estado != EstadoBorrador()

    def puede_aprobar(self, horario: Horario) -> bool:
        return self.puede_ver(horario.carrera) and horario.estado.permite_revision

    def puede_modificar(self, horario: Horario) -> bool:
        return self.puede_aprobar(horario)

    def interesado_en(self, evento: Evento) -> bool:
        return evento.tipo.name == "ENVIADO" and self.puede_ver(evento.carrera)

    def datos_extra(self) -> dict:
        return {"facultad": self.facultad_asignada.id}


class UsuarioConsulta(Usuario):
    CLAVE = "CONSULTA"

    @property
    def rol(self) -> str:
        return "Estudiante"

    @property
    def alcance(self) -> str:
        return "Horarios aprobados"

    def puede_generar(self) -> bool:
        return False

    def puede_ver(self, carrera: Carrera) -> bool:
        return True

    def puede_aprobar(self, horario: Horario) -> bool:
        return False

    def puede_modificar(self, horario: Horario) -> bool:
        return False

    def puede_consultar(self, horario: Horario) -> bool:
        return super().puede_consultar(horario) and horario.estado == EstadoAprobado()

    def interesado_en(self, evento: Evento) -> bool:
        return False


class UsuarioDocente(UsuarioConsulta):
    CLAVE = "DOCENTE"

    def __init__(self, id: str, nombre: str, nombre_usuario: str, email: str, contrasena: str | Credencial,
                 docente: Docente):
        super().__init__(id, nombre, nombre_usuario, email, contrasena)
        self.docente = docente

    @property
    def rol(self) -> str:
        return "Docente"

    @property
    def alcance(self) -> str:
        return self.docente.facultad.nombre

    def puede_ver(self, carrera: Carrera) -> bool:
        return carrera.facultad == self.docente.facultad

    def interesado_en(self, evento: Evento) -> bool:
        return evento.tipo.name == "APROBADO" and self.puede_ver(evento.carrera)

    @property
    def docente_asociado(self) -> Docente:
        return self.docente

    def datos_extra(self) -> dict:
        return {"docente": self.docente.id}
