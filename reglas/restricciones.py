from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Callable, Iterable

if TYPE_CHECKING:
    from modelos.catalogo import CatalogoAcademico
    from modelos.horario import SesionClase


class Restriccion(ABC):
    def __init__(self, id: int, tipo: str, descripcion: str, prioridad: int = 1, activa: bool = True):
        self.id = id
        self.tipo = tipo
        self.descripcion = descripcion
        self.prioridad = prioridad
        self.activa = activa

    @property
    def prioridad(self) -> int:
        return self.__prioridad

    @prioridad.setter
    def prioridad(self, valor: int) -> None:
        if int(valor) not in (1, 2):
            raise ValueError("La prioridad es 1 (obligatoria) o 2 (deseable)")
        self.__prioridad = int(valor)

    @property
    def es_obligatoria(self) -> bool:
        return self.prioridad == 1

    @abstractmethod
    def validar(self, sesion: SesionClase, sesiones: list[SesionClase]) -> str | None: ...

    def hojas(self) -> list[Restriccion]:
        return [self]

    def configuracion(self) -> dict:
        return {"clase": type(self).__name__, "id": self.id, "prioridad": self.prioridad,
                "activa": self.activa, "parametros": self._parametros()}

    def _parametros(self) -> dict:
        return {}

    @classmethod
    def _crear(cls, id: int, parametros: dict, catalogo: CatalogoAcademico) -> Restriccion:
        return cls(id)

    @staticmethod
    def desde_configuracion(datos: dict, catalogo: CatalogoAcademico) -> Restriccion:
        clases = {c.__name__: c for c in Restriccion._subclases()}
        restriccion = clases[datos["clase"]]._crear(datos["id"], datos.get("parametros", {}), catalogo)
        restriccion.prioridad = datos.get("prioridad", restriccion.prioridad)
        restriccion.activa = datos.get("activa", True)
        return restriccion

    @staticmethod
    def _subclases(clase=None) -> list[type]:
        clase = clase or Restriccion
        return [s for hija in clase.__subclasses__() for s in (hija, *Restriccion._subclases(hija))]

    def __str__(self) -> str:
        return f"[{self.tipo} | {'obligatoria' if self.es_obligatoria else 'deseable'}] {self.descripcion}"


class RestriccionDisponibilidad(Restriccion):
    def __init__(self, id: int, prioridad: int = 1):
        super().__init__(id, "Disponibilidad", "El docente y el aula deben estar disponibles y el docente "
                         "no puede pasar su carga horaria máxima", prioridad)

    def validar(self, sesion, sesiones):
        docente, aula, franja = sesion.docente, sesion.aula, sesion.franja
        if not docente.esta_disponible(franja):
            return f"{docente.nombre} no está disponible el {franja}"
        if not aula.verificar_disponibilidad(franja):
            return f"{aula.nombre} no está disponible el {franja}"
        horas = docente.calcular_carga_horaria(s for s in sesiones if s is not sesion) + franja.duracion_horas
        if horas > docente.carga_horaria_maxima:
            return f"{docente.nombre} superaría su carga máxima ({horas} h de {docente.carga_horaria_maxima} h)"
        return None


class RestriccionEspacio(Restriccion):
    def __init__(self, id: int, prioridad: int = 1):
        super().__init__(id, "Espacio", "El espacio debe tener capacidad suficiente y ser del tipo requerido",
                         prioridad)

    def validar(self, sesion, sesiones):
        aula, curso = sesion.aula, sesion.curso
        if curso.numero_estudiantes > aula.capacidad:
            return (f"{aula.nombre} (capacidad {aula.capacidad}) no alcanza para "
                    f"{curso.numero_estudiantes} estudiantes del paralelo {curso.nombre}")
        if not aula.cumple_requisitos(curso.numero_estudiantes, sesion.especialidad_requerida):
            if sesion.requiere_laboratorio:
                return f"{sesion.materia.nombre} necesita laboratorio de {sesion.especialidad_requerida} y {aula.nombre} no lo es"
            return f"{aula.nombre} es un laboratorio; la sesión teórica de {sesion.materia.nombre} va en aula"
        if aula.facultad != curso.carrera.facultad:
            return f"{aula.nombre} pertenece a otra facultad"
        return None


class RestriccionCompatibilidadGrupos(Restriccion):
    def __init__(self, id: int, prioridad: int = 1):
        super().__init__(id, "Cruce de horarios", "Sin cruces de paralelo, docente o aula en la misma franja",
                         prioridad)

    def validar(self, sesion, sesiones):
        for otra in sesiones:
            if otra is sesion or otra.franja != sesion.franja:
                continue
            if otra.curso == sesion.curso:
                return f"El paralelo {sesion.curso.nombre} tiene dos clases el {sesion.franja}"
            if otra.docente == sesion.docente:
                return f"{sesion.docente.nombre} tiene dos clases el {sesion.franja}"
            if otra.aula == sesion.aula:
                return f"{sesion.aula.nombre} está ocupada dos veces el {sesion.franja}"
        return None


class RestriccionDocenteHabilitado(Restriccion):
    def __init__(self, id: int, prioridad: int = 1):
        super().__init__(id, "Docente habilitado", "El docente debe estar habilitado para dictar la materia",
                         prioridad)

    def validar(self, sesion, sesiones):
        if not sesion.docente.puede_dictar(sesion.materia):
            return f"{sesion.docente.nombre} no está habilitado para {sesion.materia.nombre}"
        return None


class RestriccionActividadesDocente(Restriccion):
    def __init__(self, id: int, catalogo: CatalogoAcademico, prioridad: int = 1):
        super().__init__(id, "Tutorías y actividades", "Las clases no pueden coincidir con tutorías ni con "
                         "otras actividades del docente", prioridad)
        self.catalogo = catalogo

    @classmethod
    def _crear(cls, id, parametros, catalogo):
        return cls(id, catalogo)

    def validar(self, sesion, sesiones):
        for actividad in self.catalogo.actividades_en(sesion.franja):
            if not actividad.verificar_compatibilidad(sesion):
                return f"Coincide con {actividad.describir()}"
        return None


class RestriccionDistribucionSemanal(Restriccion):
    def __init__(self, id: int, prioridad: int = 2):
        super().__init__(id, "Distribución semanal", "Una materia no debería repetirse el mismo día en un paralelo",
                         prioridad)

    def validar(self, sesion, sesiones):
        for otra in sesiones:
            if (otra is not sesion and otra.curso == sesion.curso and otra.materia == sesion.materia
                    and otra.franja.dia is sesion.franja.dia):
                return f"{sesion.materia.nombre} se repite el {sesion.franja.dia.value} en el paralelo {sesion.curso.nombre}"
        return None


class RestriccionFranjaBloqueada(Restriccion):
    def __init__(self, id: int, carrera_id: str, franjas: Iterable[str], motivo: str, prioridad: int = 1):
        if not str(motivo).strip():
            raise ValueError("Indique el motivo del bloqueo")
        self.carrera_id = carrera_id
        self.franjas = frozenset(franjas)
        if not self.franjas:
            raise ValueError("Seleccione al menos una franja para bloquear")
        super().__init__(id, "Restricción de carrera", f"{carrera_id}: {motivo.strip()}", prioridad)
        self.motivo = motivo.strip()

    @classmethod
    def _crear(cls, id, parametros, catalogo):
        return cls(id, parametros["carrera"], parametros["franjas"], parametros["motivo"])

    def _parametros(self):
        return {"carrera": self.carrera_id, "franjas": sorted(self.franjas), "motivo": self.motivo}

    def validar(self, sesion, sesiones):
        if sesion.curso.carrera.id == self.carrera_id and sesion.franja.id in self.franjas:
            return f"{sesion.curso.carrera.nombre} no programa clases el {sesion.franja}: {self.motivo}"
        return None


# Patrón Composite: un conjunto de restricciones se usa igual que una sola restricción
class ConjuntoRestricciones(Restriccion):
    def __init__(self, nombre: str, hijos: Iterable[Restriccion] = ()):
        super().__init__(0, nombre, nombre)
        self.__hijos: list[Restriccion] = list(hijos)

    def agregar(self, restriccion: Restriccion) -> None:
        self.__hijos.append(restriccion)

    def quitar(self, restriccion: Restriccion) -> None:
        self.__hijos.remove(restriccion)

    def validar(self, sesion, sesiones):
        for hijo in self.__hijos:
            if hijo.activa and (problema := hijo.validar(sesion, sesiones)):
                return problema
        return None

    def hojas(self) -> list[Restriccion]:
        return [h for hijo in self.__hijos for h in hijo.hojas()]

    def filtrar(self, condicion: Callable[[Restriccion], bool]) -> ConjuntoRestricciones:
        return ConjuntoRestricciones(self.tipo, [h for h in self.hojas() if h.activa and condicion(h)])

    def siguiente_id(self) -> int:
        return max((h.id for h in self.hojas()), default=0) + 1

    def __iter__(self):
        return iter(self.__hijos)

    def __len__(self) -> int:
        return len(self.__hijos)
