from __future__ import annotations

import re
from enum import Enum
from typing import TYPE_CHECKING, Iterable

from modelos.base import Consultable, Entidad
from modelos.disponibilidad import Disponibilidad

if TYPE_CHECKING:
    from modelos.actividades import ActividadDocente
    from modelos.horario import SesionClase
    from modelos.tiempo import FranjaHoraria


class TipoMateria(Enum):
    TEORICA = "Teórica"
    PRACTICA = "Práctica"
    TEORICO_PRACTICA = "Teórico-práctica"


class Facultad(Entidad):
    def __init__(self, id: str, nombre: str):
        super().__init__(id, nombre)
        self.__carreras: list[Carrera] = []

    # Composición: la carrera solo se crea desde su facultad
    def agregar_carrera(self, id: str, nombre: str) -> Carrera:
        if any(c.id == id for c in self.__carreras):
            raise ValueError(f"Ya existe una carrera con el código {id}")
        carrera = Carrera(id, nombre, self)
        self.__carreras.append(carrera)
        return carrera

    def eliminar_carrera(self, carrera: Carrera) -> None:
        self.__carreras.remove(carrera)

    def listar_carreras(self) -> list[Carrera]:
        return list(self.__carreras)

    def __iter__(self):
        return iter(self.__carreras)

    def __len__(self) -> int:
        return len(self.__carreras)

    def describir(self) -> str:
        return f"{self.nombre} ({len(self)} carrera(s))"


class Carrera(Entidad, Consultable):
    PARALELOS_PERMITIDOS = ("A", "B")

    def __init__(self, id: str, nombre: str, facultad: Facultad):
        super().__init__(id, nombre)
        self.facultad = facultad
        self.__materias: list[Materia] = []
        self.__paralelos: list[CursoParalelo] = []

    @property
    def materias(self) -> tuple[Materia, ...]:
        return tuple(self.__materias)

    @property
    def paralelos(self) -> tuple[CursoParalelo, ...]:
        return tuple(self.__paralelos)

    @property
    def niveles(self) -> list[int]:
        return sorted({p.nivel for p in self.__paralelos} | {m.nivel for m in self.__materias})

    def agregar_materia(self, id: str, nombre: str, nivel: int, sesiones_semanales: int,
                        tipo: TipoMateria = TipoMateria.TEORICA,
                        especialidad_laboratorio: str | None = None) -> Materia:
        materia = Materia(id, nombre, nivel, sesiones_semanales, tipo, self, especialidad_laboratorio)
        self.__materias.append(materia)
        return materia

    def eliminar_materia(self, materia: Materia) -> None:
        self.__materias.remove(materia)

    def agregar_paralelo(self, nombre: str, nivel: int, numero_estudiantes: int) -> CursoParalelo:
        nombre = str(nombre).strip().upper()
        if nombre not in self.PARALELOS_PERMITIDOS:
            raise ValueError(f"Paralelo «{nombre}» no permitido. Use: {', '.join(self.PARALELOS_PERMITIDOS)}")
        if any(p.nombre == nombre and p.nivel == nivel for p in self.__paralelos):
            raise ValueError(f"El paralelo {nombre} del nivel {nivel} ya existe en {self.nombre}")
        paralelo = CursoParalelo(f"{self.id}-N{nivel}{nombre}", nombre, nivel, numero_estudiantes, self)
        self.__paralelos.append(paralelo)
        return paralelo

    def eliminar_paralelo(self, paralelo: CursoParalelo) -> None:
        self.__paralelos.remove(paralelo)

    def materias_de_nivel(self, nivel: int) -> list[Materia]:
        return [m for m in self.__materias if m.nivel == nivel]

    def __contains__(self, elemento) -> bool:
        return elemento in self.__materias or elemento in self.__paralelos

    def participa_en(self, sesion: SesionClase) -> bool:
        return sesion.curso.carrera == self

    def describir(self) -> str:
        return f"{self.nombre} · {len(self.__materias)} materias · {len(self.__paralelos)} paralelos"


class Materia(Entidad, Consultable):
    def __init__(self, id: str, nombre: str, nivel: int, sesiones_semanales: int,
                 tipo: TipoMateria, carrera: Carrera, especialidad_laboratorio: str | None = None):
        super().__init__(id, nombre)
        self.carrera = carrera
        self.nivel = nivel
        self.__sesiones_semanales = 1
        self.configurar(tipo, sesiones_semanales, especialidad_laboratorio)

    @property
    def nivel(self) -> int:
        return self.__nivel

    @nivel.setter
    def nivel(self, valor: int) -> None:
        if not 1 <= int(valor) <= 10:
            raise ValueError("El nivel debe estar entre 1 y 10")
        self.__nivel = int(valor)

    @property
    def tipo(self) -> TipoMateria:
        return self.__tipo

    @property
    def especialidad_laboratorio(self) -> str | None:
        return self.__especialidad

    @property
    def sesiones_semanales(self) -> int:
        return self.__sesiones_semanales

    @sesiones_semanales.setter
    def sesiones_semanales(self, valor: int) -> None:
        self.configurar(self.__tipo, valor, self.__especialidad)

    def configurar(self, tipo: TipoMateria, sesiones_semanales: int, especialidad: str | None = None) -> None:
        especialidad = (especialidad or "").strip() or None
        sesiones_semanales = int(sesiones_semanales)
        if tipo is not TipoMateria.TEORICA and not especialidad:
            raise ValueError(f"Una materia {tipo.value.lower()} necesita indicar su laboratorio")
        if not 1 <= sesiones_semanales <= 5:
            raise ValueError("Una materia debe tener entre 1 y 5 sesiones semanales")
        if tipo is TipoMateria.TEORICO_PRACTICA and sesiones_semanales < 2:
            raise ValueError("Una materia teórico-práctica necesita al menos 2 sesiones (teoría y práctica)")
        self.__tipo = tipo
        self.__especialidad = None if tipo is TipoMateria.TEORICA else especialidad
        self.__sesiones_semanales = sesiones_semanales

    @property
    def requiere_laboratorio(self) -> bool:
        return self.__tipo is not TipoMateria.TEORICA

    def definir_requisitos_espacio(self) -> list[str | None]:
        n = self.__sesiones_semanales
        if self.__tipo is TipoMateria.TEORICA:
            return [None] * n
        if self.__tipo is TipoMateria.PRACTICA:
            return [self.__especialidad] * n
        return [None] * (n - 1) + [self.__especialidad]

    def participa_en(self, sesion: SesionClase) -> bool:
        return sesion.materia == self

    def describir(self) -> str:
        laboratorio = f" · laboratorio de {self.__especialidad}" if self.__especialidad else ""
        return f"{self.nombre} · nivel {self.nivel} · {self.__tipo.value} · {self.__sesiones_semanales} ses./sem.{laboratorio}"


class CursoParalelo(Entidad, Consultable):
    def __init__(self, id: str, nombre: str, nivel: int, numero_estudiantes: int, carrera: Carrera):
        super().__init__(id, nombre)
        self.nivel = nivel
        self.carrera = carrera
        self.numero_estudiantes = numero_estudiantes

    @property
    def numero_estudiantes(self) -> int:
        return self.__numero_estudiantes

    @numero_estudiantes.setter
    def numero_estudiantes(self, valor: int) -> None:
        if not 1 <= int(valor) <= 200:
            raise ValueError("Un paralelo debe tener entre 1 y 200 estudiantes")
        self.__numero_estudiantes = int(valor)

    def participa_en(self, sesion: SesionClase) -> bool:
        return sesion.curso == self

    def describir(self) -> str:
        return f"{self.carrera.nombre} · {self} · {self.numero_estudiantes} estudiantes"

    def __str__(self) -> str:
        return f"Nivel {self.nivel} - Paralelo {self.nombre}"


class Docente(Entidad, Consultable):
    FUNCIONES = ("Docencia", "Investigación", "Vinculación", "Gestión")

    def __init__(self, id: str, nombre: str, cedula: str, email: str, facultad: Facultad,
                 carga_horaria_maxima: int, funciones: Iterable[str] = ("Docencia",)):
        super().__init__(id, nombre)
        self.cedula = cedula
        self.email = email
        self.facultad = facultad
        self.carga_horaria_maxima = carga_horaria_maxima
        self.funciones = list(funciones)
        self.disponibilidad = Disponibilidad()
        self.__materias_habilitadas: set[str] = set()
        self.__actividades: list[ActividadDocente] = []

    @property
    def cedula(self) -> str:
        return self.__cedula

    @cedula.setter
    def cedula(self, valor: str) -> None:
        valor = str(valor).strip()
        if not re.fullmatch(r"\d{10}", valor):
            raise ValueError("La cédula debe tener 10 dígitos")
        self.__cedula = valor

    @property
    def email(self) -> str:
        return self.__email

    @email.setter
    def email(self, valor: str) -> None:
        valor = str(valor).strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", valor):
            raise ValueError("Correo electrónico no válido")
        self.__email = valor

    @property
    def carga_horaria_maxima(self) -> int:
        return self.__carga_maxima

    @carga_horaria_maxima.setter
    def carga_horaria_maxima(self, valor: int) -> None:
        if not 2 <= int(valor) <= 40:
            raise ValueError("La carga horaria máxima debe estar entre 2 y 40 horas")
        self.__carga_maxima = int(valor)

    @property
    def materias_habilitadas(self) -> frozenset[str]:
        return frozenset(self.__materias_habilitadas)

    def habilitar_materias(self, *materias) -> None:
        self.__materias_habilitadas.update(m.id for m in materias)

    def definir_materias(self, materias: Iterable) -> None:
        self.__materias_habilitadas = {m.id for m in materias}

    def deshabilitar_materia(self, materia) -> None:
        self.__materias_habilitadas.discard(materia.id)

    def puede_dictar(self, materia) -> bool:
        return materia.id in self.__materias_habilitadas

    def registrar_disponibilidad(self, franja: FranjaHoraria, disponible: bool) -> None:
        self.disponibilidad.registrar(franja, disponible)

    def esta_disponible(self, franja: FranjaHoraria) -> bool:
        return self.disponibilidad.esta_disponible(franja)

    @property
    def actividades(self) -> tuple[ActividadDocente, ...]:
        return tuple(self.__actividades)

    def agregar_actividad(self, actividad: ActividadDocente) -> None:
        if actividad.docente != self:
            raise ValueError("La actividad pertenece a otro docente")
        if self.actividad_en(actividad.franja):
            raise ValueError(f"{self.nombre} ya tiene una actividad el {actividad.franja}")
        self.__actividades.append(actividad)

    def eliminar_actividad(self, actividad: ActividadDocente) -> None:
        self.__actividades.remove(actividad)

    def actividad_en(self, franja: FranjaHoraria) -> ActividadDocente | None:
        return next((a for a in self.__actividades if a.franja == franja), None)

    @property
    def horas_actividades(self) -> int:
        return sum(a.horas for a in self.__actividades)

    def calcular_carga_horaria(self, sesiones: Iterable[SesionClase]) -> int:
        horas_clase = sum(s.franja.duracion_horas for s in sesiones if s.docente == self)
        return horas_clase + self.horas_actividades

    def participa_en(self, sesion: SesionClase) -> bool:
        return sesion.docente == self

    def describir(self) -> str:
        return f"{self.nombre} · {self.facultad.nombre} · máx. {self.carga_horaria_maxima} h · {', '.join(self.funciones)}"
