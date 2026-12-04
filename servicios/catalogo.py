from __future__ import annotations

import unicodedata
from typing import Callable, Iterable

from modelos.academico import Carrera, CursoParalelo, Docente, Facultad, Materia, TipoMateria
from modelos.actividades import ActividadDocente, ActividadInstitucional, TipoActividad, Tutoria
from modelos.base import Consultable
from modelos.catalogo import CatalogoAcademico
from modelos.espacios import Aula
from modelos.fabricas_espacios import FabricaEspacios, obtener_fabrica
from modelos.tiempo import FranjaHoraria, JornadaAcademica
from repositorios.interfaces import RepositorioCatalogo, RepositorioHorarios, RepositorioUsuarios


class ServicioCatalogo:
    def __init__(self, catalogo: CatalogoAcademico, repositorio: RepositorioCatalogo, horarios: RepositorioHorarios,
                 usuarios: RepositorioUsuarios | None = None,
                 fabrica_espacios: Callable[[Facultad], FabricaEspacios] = obtener_fabrica):
        self.catalogo = catalogo
        self.repositorio = repositorio
        self.horarios = horarios
        self.usuarios = usuarios
        self.fabrica_espacios = fabrica_espacios

    def _guardar(self) -> None:
        self.repositorio.guardar(self.catalogo)

    @staticmethod
    def _nuevo_id(prefijo: str, existentes: Iterable[str]) -> str:
        numeros = [int(i[len(prefijo):]) for i in existentes if i.startswith(prefijo) and i[len(prefijo):].isdigit()]
        return f"{prefijo}{max(numeros, default=0) + 1}"

    # Polimorfismo: docentes, aulas, materias y paralelos responden igual a consultar_horario()
    def carreras_que_usan(self, entidad: Consultable) -> list[str]:
        return [h.carrera.nombre for h in self.horarios.listar() if entidad.consultar_horario(h)]

    def _exigir_sin_uso(self, entidad: Consultable, nombre: str) -> None:
        if carreras := self.carreras_que_usan(entidad):
            raise ValueError(f"No se puede eliminar {nombre}: está asignado en el horario de {', '.join(carreras)}. "
                             "Modifique, regenere o descarte ese horario primero.")

    def agregar_carrera(self, facultad: Facultad, nombre: str) -> Carrera:
        carrera = facultad.agregar_carrera(self._codigo(nombre), nombre)
        self._guardar()
        return carrera

    def editar_carrera(self, carrera: Carrera, nombre: str) -> None:
        carrera.nombre = nombre
        self._guardar()

    def eliminar_carrera(self, carrera: Carrera) -> None:
        if self.horarios.obtener(carrera.id) is not None:
            raise ValueError(f"{carrera.nombre} tiene un horario generado. Descártelo antes de eliminar la carrera.")
        for materia in carrera.materias:
            self._quitar_habilitaciones(materia)
        for paralelo in carrera.paralelos:
            self._quitar_tutorias(paralelo)
        carrera.facultad.eliminar_carrera(carrera)
        self._guardar()

    def _codigo(self, nombre: str) -> str:
        ignorar = {"de", "del", "la", "las", "el", "los", "en", "y", "e"}
        limpio = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode().upper()
        palabras = [p for p in limpio.split() if p.lower() not in ignorar and p.isalpha()] or ["CAR"]
        base = "".join(p[0] for p in palabras)[:3]
        base = (base + palabras[0][1:])[:3] if len(base) < 3 else base
        existentes = {c.id for c in self.catalogo.carreras}
        codigo, n = base, 2
        while codigo in existentes:
            codigo, n = f"{base}{n}", n + 1
        return codigo

    def agregar_materia(self, carrera: Carrera, nombre: str, nivel: int, sesiones: int, tipo: TipoMateria,
                        laboratorio: str | None = None) -> Materia:
        self._exigir_laboratorio(carrera.facultad, tipo, laboratorio)
        materia = carrera.agregar_materia(self._nuevo_id(f"{carrera.id}-M", (m.id for m in carrera.materias)),
                                          nombre, nivel, sesiones, tipo, laboratorio)
        self._guardar()
        return materia

    def editar_materia(self, materia: Materia, nombre: str, nivel: int, sesiones: int, tipo: TipoMateria,
                       laboratorio: str | None = None) -> None:
        Materia("validacion", nombre, nivel, sesiones, tipo, materia.carrera, laboratorio)
        self._exigir_laboratorio(materia.carrera.facultad, tipo, laboratorio)
        materia.nombre, materia.nivel = nombre, nivel
        materia.configurar(tipo, sesiones, laboratorio)
        self._guardar()

    def eliminar_materia(self, materia: Materia) -> None:
        self._exigir_sin_uso(materia, materia.nombre)
        self._quitar_habilitaciones(materia)
        materia.carrera.eliminar_materia(materia)
        self._guardar()

    def _exigir_laboratorio(self, facultad: Facultad, tipo: TipoMateria, laboratorio: str | None) -> None:
        if tipo is TipoMateria.TEORICA:
            return
        especialidades = {a.especialidad for a in self.catalogo.aulas_de(facultad) if a.es_laboratorio}
        if laboratorio not in especialidades:
            disponibles = ", ".join(sorted(especialidades)) or "ninguno"
            raise ValueError(f"{facultad.nombre} no tiene laboratorios de «{laboratorio or '-'}». "
                             f"Disponibles: {disponibles}")

    def _quitar_habilitaciones(self, materia: Materia) -> None:
        for docente in self.catalogo.docentes:
            docente.deshabilitar_materia(materia)

    def agregar_paralelo(self, carrera: Carrera, nombre: str, nivel: int, estudiantes: int) -> CursoParalelo:
        paralelo = carrera.agregar_paralelo(nombre, nivel, estudiantes)
        self._guardar()
        return paralelo

    def editar_paralelo(self, paralelo: CursoParalelo, estudiantes: int) -> None:
        paralelo.numero_estudiantes = estudiantes
        self._guardar()

    def eliminar_paralelo(self, paralelo: CursoParalelo) -> None:
        self._exigir_sin_uso(paralelo, f"el paralelo {paralelo.nombre}")
        self._quitar_tutorias(paralelo)
        paralelo.carrera.eliminar_paralelo(paralelo)
        self._guardar()

    def _quitar_tutorias(self, paralelo: CursoParalelo) -> None:
        for actividad in self.catalogo.actividades:
            if isinstance(actividad, Tutoria) and actividad.curso == paralelo:
                actividad.docente.eliminar_actividad(actividad)

    def agregar_docente(self, facultad: Facultad, nombre: str, cedula: str, email: str, carga_maxima: int,
                        funciones: Iterable[str], materias: Iterable[Materia]) -> Docente:
        self._exigir_cedula_unica(cedula)
        docente = Docente(self._nuevo_id(f"{facultad.id}-D", (d.id for d in self.catalogo.docentes)), nombre,
                          cedula, email, facultad, carga_maxima, list(funciones) or ["Docencia"])
        docente.definir_materias(materias)
        self.catalogo.agregar_docente(docente)
        self._guardar()
        return docente

    def editar_docente(self, docente: Docente, nombre: str, cedula: str, email: str, carga_maxima: int,
                       funciones: Iterable[str], materias: Iterable[Materia]) -> None:
        Docente("validacion", nombre, cedula, email, docente.facultad, carga_maxima)
        self._exigir_cedula_unica(cedula, docente)
        docente.nombre, docente.cedula, docente.email = nombre, cedula, email
        docente.carga_horaria_maxima = carga_maxima
        docente.funciones = list(funciones) or ["Docencia"]
        docente.definir_materias(materias)
        self._guardar()

    def eliminar_docente(self, docente: Docente) -> None:
        self._exigir_sin_uso(docente, docente.nombre)
        if self.usuarios and any(getattr(u, "docente", None) == docente for u in self.usuarios.listar()):
            raise ValueError(f"{docente.nombre} tiene una cuenta de usuario. Elimine la cuenta primero.")
        self.catalogo.docentes.remove(docente)
        self._guardar()

    def _exigir_cedula_unica(self, cedula: str, actual: Docente | None = None) -> None:
        if any(d.cedula == cedula.strip() and d != actual for d in self.catalogo.docentes):
            raise ValueError(f"Ya existe un docente con la cédula {cedula}")

    def especialidades(self, facultad: Facultad) -> tuple[str, ...]:
        return self.fabrica_espacios(facultad).especialidades

    def agregar_espacio(self, facultad: Facultad, es_laboratorio: bool, nombre: str, capacidad: int,
                        especialidad: str | None = None) -> Aula:
        fabrica = self.fabrica_espacios(facultad)
        id = self._nuevo_id(f"{facultad.id}-E", (a.id for a in self.catalogo.aulas))
        if es_laboratorio:
            espacio = fabrica.crear_laboratorio(id, nombre, capacidad, especialidad)
        else:
            espacio = fabrica.crear_aula(id, nombre, capacidad)
        self.catalogo.agregar_aula(espacio)
        self._guardar()
        return espacio

    def editar_espacio(self, espacio: Aula, nombre: str, capacidad: int) -> None:
        Aula("validacion", nombre, capacidad, espacio.facultad)
        espacio.nombre, espacio.capacidad = nombre, capacidad
        self._guardar()

    def eliminar_espacio(self, espacio: Aula) -> None:
        self._exigir_sin_uso(espacio, espacio.nombre)
        self.catalogo.aulas.remove(espacio)
        self._guardar()

    def agregar_jornada(self, nombre: str, inicio: str, fin: str, duracion: int) -> JornadaAcademica:
        jornada = JornadaAcademica(self._nuevo_id("J", (j.id for j in self.catalogo.jornadas)), nombre, inicio,
                                   fin, duracion)
        self.catalogo.agregar_jornada(jornada)
        self._guardar()
        return jornada

    def editar_jornada(self, jornada: JornadaAcademica, nombre: str, inicio: str, fin: str, duracion: int) -> None:
        prueba = JornadaAcademica(jornada.id, nombre, inicio, fin, duracion)
        if any(prueba.se_superpone(j) for j in self.catalogo.jornadas if j is not jornada):
            raise ValueError(f"La jornada {nombre} se cruza con otra jornada registrada")
        nuevas = {f.id for f in prueba.franjas}
        self._exigir_franjas_libres([f for f in jornada.franjas if f.id not in nuevas], jornada.nombre)
        jornada.nombre = nombre
        jornada.configurar(inicio, fin, duracion)
        self._limpiar_disponibilidad()
        self._guardar()

    def eliminar_jornada(self, jornada: JornadaAcademica) -> None:
        self._exigir_franjas_libres(jornada.franjas, jornada.nombre)
        self.catalogo.jornadas.remove(jornada)
        self._limpiar_disponibilidad()
        self._guardar()

    def _exigir_franjas_libres(self, franjas: list[FranjaHoraria], nombre: str) -> None:
        ids = {f.id for f in franjas}
        carreras = [h.carrera.nombre for h in self.horarios.listar() if any(s.franja.id in ids for s in h)]
        if carreras:
            raise ValueError(f"La jornada {nombre} tiene clases en el horario de {', '.join(carreras)}. "
                             "Descarte esos horarios antes de cambiarla.")
        if any(a.franja.id in ids for a in self.catalogo.actividades):
            raise ValueError(f"Hay tutorías o actividades registradas en la jornada {nombre}. Elimínelas primero.")

    def _limpiar_disponibilidad(self) -> None:
        validas = {f.id for f in self.catalogo.franjas}
        for recurso in [*self.catalogo.docentes, *self.catalogo.aulas]:
            recurso.disponibilidad.conservar(validas)

    def alternar_disponibilidad(self, recurso: Docente | Aula, franja: FranjaHoraria) -> bool:
        disponible = recurso.disponibilidad.alternar(franja)
        self._guardar()
        return disponible

    def agregar_actividad(self, docente: Docente, tipo: TipoActividad, franja: FranjaHoraria,
                          curso: CursoParalelo | None, descripcion: str, id: str | None = None) -> ActividadDocente:
        id = id or self._nuevo_id("ACT", (a.id for a in self.catalogo.actividades))
        if tipo is TipoActividad.TUTORIA:
            if curso is None:
                raise ValueError("Seleccione el paralelo que recibe la tutoría")
            if curso.carrera.facultad != docente.facultad:
                raise ValueError("El paralelo debe ser de la misma facultad que el docente")
            actividad = Tutoria(id, docente, franja, curso, descripcion)
        else:
            actividad = ActividadInstitucional(id, docente, franja, tipo, descripcion)
        docente.agregar_actividad(actividad)
        self._guardar()
        return actividad

    def editar_actividad(self, actividad: ActividadDocente, tipo: TipoActividad, franja: FranjaHoraria,
                         curso: CursoParalelo | None, descripcion: str) -> ActividadDocente:
        docente = actividad.docente
        docente.eliminar_actividad(actividad)
        try:
            return self.agregar_actividad(docente, tipo, franja, curso, descripcion, actividad.id)
        except ValueError:
            docente.agregar_actividad(actividad)
            raise

    def eliminar_actividad(self, actividad: ActividadDocente) -> None:
        actividad.docente.eliminar_actividad(actividad)
        self._guardar()
