from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable

from modelos.academico import Carrera, Docente, Facultad, Materia, TipoMateria
from modelos.actividades import ActividadInstitucional, TipoActividad, Tutoria
from modelos.catalogo import CatalogoAcademico
from modelos.fabricas_espacios import obtener_fabrica
from modelos.tiempo import Dia, JornadaAcademica

# (número, sesiones semanales, tipo): Materia 1 a Materia 5 para todas las carreras
PLAN_GENERICO = (
    (1, 2, TipoMateria.TEORICA),
    (2, 2, TipoMateria.TEORICA),
    (3, 3, TipoMateria.TEORICO_PRACTICA),
    (4, 2, TipoMateria.PRACTICA),
    (5, 2, TipoMateria.TEORICA),
)


# Patrón Builder: el catálogo se arma paso a paso y el director decide el orden de los pasos
class ConstructorAcademico(ABC):
    @abstractmethod
    def reiniciar(self) -> None: ...

    @abstractmethod
    def agregar_jornada(self, id: str, nombre: str, inicio: str, fin: str, duracion: int = 2) -> None: ...

    @abstractmethod
    def agregar_facultad(self, id: str, nombre: str) -> None: ...

    @abstractmethod
    def agregar_carrera(self, id: str, nombre: str, laboratorios: dict[int, str]) -> None: ...

    @abstractmethod
    def agregar_aula(self, nombre: str, capacidad: int = 40) -> None: ...

    @abstractmethod
    def agregar_laboratorio(self, nombre: str, capacidad: int = 35, especialidad: str | None = None) -> None: ...

    @abstractmethod
    def agregar_docente(self, nombre: str, carga_maxima: int, materias: Iterable[int],
                        funciones: Iterable[str] = ("Docencia",)) -> None: ...

    @abstractmethod
    def bloquear_docente(self, dias: Iterable[Dia] = tuple(Dia), jornada: str | None = None) -> None: ...

    @abstractmethod
    def agregar_tutoria(self, franja_id: str, paralelo: str, descripcion: str) -> None: ...

    @abstractmethod
    def agregar_actividad(self, tipo: TipoActividad, franja_id: str, descripcion: str) -> None: ...

    @abstractmethod
    def bloquear_aula(self, nombre: str, franjas: Iterable[str]) -> None: ...


class ConstructorCatalogo(ConstructorAcademico):
    def __init__(self):
        self.reiniciar()

    def reiniciar(self):
        self._catalogo = CatalogoAcademico()
        self._facultad: Facultad | None = None
        self._carrera: Carrera | None = None
        self._materias: dict[int, Materia] = {}
        self._docente: Docente | None = None

    def agregar_jornada(self, id, nombre, inicio, fin, duracion=2):
        self._catalogo.agregar_jornada(JornadaAcademica(id, nombre, inicio, fin, duracion))

    def agregar_facultad(self, id, nombre):
        self._facultad = self._catalogo.agregar_facultad(Facultad(id, nombre))
        self._fabrica = obtener_fabrica(self._facultad)

    def agregar_carrera(self, id, nombre, laboratorios):
        self._carrera = self._facultad.agregar_carrera(id, nombre)
        self._materias = {
            numero: self._carrera.agregar_materia(f"{id}-M{numero}", f"Materia {numero}", 1, sesiones, tipo,
                                                  laboratorios.get(numero))
            for numero, sesiones, tipo in PLAN_GENERICO
        }
        self._carrera.agregar_paralelo("A", 1, 32)
        self._carrera.agregar_paralelo("B", 1, 30)

    def _id_espacio(self) -> str:
        return f"{self._facultad.id}-E{sum(a.facultad == self._facultad for a in self._catalogo.aulas) + 1}"

    def agregar_aula(self, nombre, capacidad=40):
        self._catalogo.agregar_aula(self._fabrica.crear_aula(self._id_espacio(), nombre, capacidad))

    def agregar_laboratorio(self, nombre, capacidad=35, especialidad=None):
        self._catalogo.agregar_aula(self._fabrica.crear_laboratorio(self._id_espacio(), nombre, capacidad,
                                                                   especialidad))

    def agregar_docente(self, nombre, carga_maxima, materias, funciones=("Docencia",)):
        numero = len(self._catalogo.docentes_de(self._facultad)) + 1
        usuario = nombre.split()[-1].lower().translate(str.maketrans("áéíóúñ", "aeioun"))
        self._docente = Docente(f"{self._facultad.id}-D{numero}", nombre, f"13{len(self._catalogo.docentes) + 1:08d}",
                                f"{usuario}@academa.edu.ec", self._facultad, carga_maxima, funciones)
        self._docente.habilitar_materias(*(self._materias[n] for n in materias))
        self._catalogo.agregar_docente(self._docente)

    def bloquear_docente(self, dias=tuple(Dia), jornada=None):
        for franja in self._catalogo.franjas:
            if franja.dia in dias and (jornada is None or franja.jornada == jornada):
                self._docente.registrar_disponibilidad(franja, False)

    def _id_actividad(self) -> str:
        return f"ACT{len(self._catalogo.actividades) + 1}"

    def agregar_tutoria(self, franja_id, paralelo, descripcion):
        curso = next(p for p in self._carrera.paralelos if p.nombre == paralelo)
        self._docente.agregar_actividad(Tutoria(self._id_actividad(), self._docente,
                                                self._catalogo.franja(franja_id), curso, descripcion))

    def agregar_actividad(self, tipo, franja_id, descripcion):
        self._docente.agregar_actividad(ActividadInstitucional(self._id_actividad(), self._docente,
                                                               self._catalogo.franja(franja_id), tipo, descripcion))

    def bloquear_aula(self, nombre, franjas):
        aula = next(a for a in self._catalogo.aulas if a.nombre == nombre)
        for franja_id in franjas:
            aula.registrar_disponibilidad(self._catalogo.franja(franja_id), False)

    # Último paso del Builder: entrega el catálogo ya armado
    def obtener_resultado(self) -> CatalogoAcademico:
        catalogo = self._catalogo
        self.reiniciar()
        return catalogo


class DirectorUniversidad:
    def construir_demo(self, c: ConstructorAcademico) -> None:
        c.reiniciar()
        c.agregar_jornada("J1", "Matutina", "07:00", "13:00")
        c.agregar_jornada("J2", "Vespertina", "14:00", "18:00")

        c.agregar_facultad("FCI", "Facultad de Ciencias Informáticas")
        c.agregar_carrera("SOF", "Ingeniería en Software", {3: "Cómputo", 4: "Cómputo"})
        c.agregar_aula("Aula 101")
        c.agregar_aula("Aula 102")
        c.agregar_laboratorio("Lab. Cómputo 1")
        c.agregar_laboratorio("Lab. Cómputo 2")
        c.agregar_docente("Ing. Pérez", 20, [1, 3], ["Docencia", "Investigación"])
        c.agregar_tutoria("JUE-14", "A", "Tutoría de Materia 1")
        c.agregar_actividad(TipoActividad.INVESTIGACION, "MIE-16", "Proyecto de investigación")
        c.agregar_docente("Ing. Mora", 20, [2, 4], ["Docencia", "Vinculación"])
        c.bloquear_docente([Dia.VIERNES])
        c.agregar_docente("Ing. Zambrano", 16, [3, 4, 5])
        c.bloquear_docente(jornada="Vespertina")
        c.agregar_docente("Ing. Cedeño", 20, [1, 2, 5], ["Docencia", "Gestión"])
        c.bloquear_docente([Dia.LUNES], "Matutina")
        c.agregar_actividad(TipoActividad.GESTION, "VIE-16", "Comisión académica")

        c.agregar_facultad("FCM", "Facultad de Ciencias Médicas")
        c.agregar_carrera("MED", "Medicina", {3: "Anatomía", 4: "Simulación clínica"})
        c.agregar_aula("Aula M-201")
        c.agregar_aula("Aula M-202")
        c.agregar_aula("Sala de seminarios", 20)
        c.agregar_laboratorio("Lab. Anatomía", especialidad="Anatomía")
        c.agregar_laboratorio("Lab. Simulación Clínica", especialidad="Simulación clínica")
        c.agregar_docente("Dr. Vera", 20, [1, 2], ["Docencia", "Vinculación"])
        c.agregar_actividad(TipoActividad.VINCULACION, "MIE-07", "Brigada de salud comunitaria")
        c.agregar_docente("Dra. Loor", 20, [3, 4], ["Docencia", "Investigación"])
        c.bloquear_docente([Dia.MARTES])
        c.agregar_tutoria("LUN-16", "B", "Tutoría de Materia 3")
        c.agregar_docente("Dr. Macías", 20, [3, 4, 5])
        c.bloquear_docente(jornada="Matutina")
        c.agregar_docente("Dra. Intriago", 20, [1, 2, 5])
        c.bloquear_docente([Dia.JUEVES])

        c.agregar_facultad("FCQ", "Facultad de Ciencias Químicas")
        c.agregar_carrera("QUI", "Química", {3: "Química", 4: "Química"})
        c.agregar_aula("Aula Q-301")
        c.agregar_aula("Aula Q-302")
        c.agregar_laboratorio("Lab. Química General")
        c.agregar_laboratorio("Lab. Química Orgánica")
        c.bloquear_aula("Aula Q-302", ["MIE-14", "MIE-16"])
        c.agregar_docente("Q.F. Alcívar", 20, [1, 3])
        c.agregar_docente("Lic. Moreira", 20, [2, 4])
        c.bloquear_docente([Dia.LUNES])
        c.agregar_docente("Q.F. Delgado", 20, [3, 4, 5], ["Docencia", "Investigación"])
        c.agregar_tutoria("MAR-11", "A", "Tutoría de Materia 4")
        c.agregar_docente("Lic. Chávez", 20, [1, 2, 5], ["Docencia", "Gestión"])
        c.agregar_actividad(TipoActividad.GESTION, "JUE-14", "Coordinación de laboratorio")
