from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Callable

from modelos.academico import Docente, Facultad, TipoMateria
from modelos.actividades import ActividadInstitucional, TipoActividad, Tutoria
from modelos.catalogo import CatalogoAcademico
from modelos.disponibilidad import Disponibilidad
from modelos.espacios import Aula, Laboratorio
from modelos.estados import EstadoHorario
from modelos.horario import Horario, SesionClase
from modelos.registros import Notificacion, RegistroBitacora
from modelos.tiempo import JornadaAcademica
from modelos.usuarios import Usuario
from repositorios.memoria import (RepositorioCatalogoMemoria, RepositorioEventosMemoria, RepositorioHorariosMemoria,
                                  RepositorioNotificacionesMemoria, RepositorioRestriccionesMemoria,
                                  RepositorioUsuariosMemoria)

ESQUEMA = """
CREATE TABLE IF NOT EXISTS facultades (id TEXT PRIMARY KEY, nombre TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS carreras (id TEXT PRIMARY KEY, nombre TEXT NOT NULL,
    facultad_id TEXT NOT NULL REFERENCES facultades(id));
CREATE TABLE IF NOT EXISTS materias (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, nivel INTEGER NOT NULL,
    sesiones INTEGER NOT NULL, tipo TEXT NOT NULL, laboratorio TEXT,
    carrera_id TEXT NOT NULL REFERENCES carreras(id));
CREATE TABLE IF NOT EXISTS paralelos (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, nivel INTEGER NOT NULL,
    estudiantes INTEGER NOT NULL, carrera_id TEXT NOT NULL REFERENCES carreras(id));
CREATE TABLE IF NOT EXISTS jornadas (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, inicio TEXT NOT NULL,
    fin TEXT NOT NULL, duracion INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS espacios (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, capacidad INTEGER NOT NULL,
    facultad_id TEXT NOT NULL REFERENCES facultades(id), especialidad TEXT, detalles TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docentes (id TEXT PRIMARY KEY, nombre TEXT NOT NULL, cedula TEXT NOT NULL,
    email TEXT NOT NULL, facultad_id TEXT NOT NULL REFERENCES facultades(id), carga_maxima INTEGER NOT NULL,
    funciones TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS docente_materias (docente_id TEXT NOT NULL REFERENCES docentes(id),
    materia_id TEXT NOT NULL REFERENCES materias(id), PRIMARY KEY (docente_id, materia_id));
CREATE TABLE IF NOT EXISTS no_disponibilidad (recurso TEXT NOT NULL, recurso_id TEXT NOT NULL,
    franja_id TEXT NOT NULL, PRIMARY KEY (recurso, recurso_id, franja_id));
CREATE TABLE IF NOT EXISTS actividades (id TEXT PRIMARY KEY, tipo TEXT NOT NULL,
    docente_id TEXT NOT NULL REFERENCES docentes(id), franja_id TEXT NOT NULL,
    paralelo_id TEXT REFERENCES paralelos(id), descripcion TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS restricciones (id INTEGER PRIMARY KEY, clase TEXT NOT NULL, prioridad INTEGER NOT NULL,
    activa INTEGER NOT NULL, parametros TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS usuarios (id TEXT PRIMARY KEY, rol TEXT NOT NULL, nombre TEXT NOT NULL,
    nombre_usuario TEXT NOT NULL UNIQUE, email TEXT NOT NULL, sal TEXT NOT NULL, hash TEXT NOT NULL,
    extra TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS horarios (carrera_id TEXT PRIMARY KEY, id TEXT NOT NULL, version INTEGER NOT NULL,
    estado TEXT NOT NULL, estrategia TEXT NOT NULL, fecha_generacion TEXT NOT NULL, revisado_por TEXT,
    fecha_revision TEXT, observacion TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sesiones (carrera_id TEXT NOT NULL REFERENCES horarios(carrera_id) ON DELETE CASCADE,
    id INTEGER NOT NULL, materia_id TEXT NOT NULL, docente_id TEXT NOT NULL, paralelo_id TEXT NOT NULL,
    aula_id TEXT NOT NULL, franja_id TEXT NOT NULL, especialidad TEXT, PRIMARY KEY (carrera_id, id));
CREATE TABLE IF NOT EXISTS bitacora (id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL, tipo TEXT NOT NULL,
    carrera_id TEXT NOT NULL, usuario TEXT NOT NULL, detalle TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notificaciones (id INTEGER PRIMARY KEY AUTOINCREMENT, usuario_id TEXT NOT NULL,
    fecha TEXT NOT NULL, mensaje TEXT NOT NULL, leida INTEGER NOT NULL DEFAULT 0);
"""

TABLAS_CATALOGO = ("actividades", "no_disponibilidad", "docente_materias", "docentes", "espacios", "paralelos",
                   "materias", "carreras", "jornadas", "facultades")


def _texto(fecha: datetime | None) -> str | None:
    return fecha.isoformat(timespec="seconds") if fecha else None


def _fecha(texto: str | None) -> datetime | None:
    return datetime.fromisoformat(texto) if texto else None

# SQLite requiere activar la comprobación de claves foráneas por conexión.
class BaseDatosSQLite:
    def __init__(self, ruta: str | Path):
        self.ruta = str(ruta)
        if self.ruta != ":memory:":
            Path(self.ruta).parent.mkdir(parents=True, exist_ok=True)
        self.__conexion = sqlite3.connect(self.ruta)
        self.__conexion.row_factory = sqlite3.Row
        self.__conexion.execute("PRAGMA foreign_keys = ON")
        self.__conexion.executescript(ESQUEMA)

    # Gestor de contexto: todo lo que se haga dentro del with es una sola transacción
    def __enter__(self) -> sqlite3.Cursor:
        self.__cursor = self.__conexion.cursor()
        return self.__cursor

    def __exit__(self, tipo, valor, traza) -> bool:
        if tipo is None:
            self.__conexion.commit()
        else:
            self.__conexion.rollback()
        self.__cursor.close()
        return False

    def consultar(self, sql: str, parametros: tuple = ()) -> list[sqlite3.Row]:
        return self.__conexion.execute(sql, parametros).fetchall()

    def cerrar(self) -> None:
        self.__conexion.close()


# Liskov: cada repositorio SQLite hereda del de memoria, llama a super() y además escribe en la base de datos
class RepositorioCatalogoSQLite(RepositorioCatalogoMemoria):
    def __init__(self, bd: BaseDatosSQLite):
        super().__init__()
        self.bd = bd

    def cargar(self):
        if super().cargar() is None and self.bd.consultar("SELECT 1 FROM facultades LIMIT 1"):
            super().guardar(self._leer())
        return super().cargar()

    def guardar(self, catalogo):
        super().guardar(catalogo)
        with self.bd as cursor:
            for tabla in TABLAS_CATALOGO:
                cursor.execute(f"DELETE FROM {tabla}")
            self._escribir(cursor, catalogo)

    @staticmethod
    def _escribir(cursor: sqlite3.Cursor, catalogo: CatalogoAcademico) -> None:
        for f in catalogo.facultades:
            cursor.execute("INSERT INTO facultades VALUES (?, ?)", (f.id, f.nombre))
        for j in catalogo.jornadas:
            cursor.execute("INSERT INTO jornadas VALUES (?, ?, ?, ?, ?)",
                           (j.id, j.nombre, j.hora_inicio, j.hora_fin, j.duracion_franja))
        for c in catalogo.carreras:
            cursor.execute("INSERT INTO carreras VALUES (?, ?, ?)", (c.id, c.nombre, c.facultad.id))
            for m in c.materias:
                cursor.execute("INSERT INTO materias VALUES (?, ?, ?, ?, ?, ?, ?)",
                               (m.id, m.nombre, m.nivel, m.sesiones_semanales, m.tipo.name,
                                m.especialidad_laboratorio, c.id))
            for p in c.paralelos:
                cursor.execute("INSERT INTO paralelos VALUES (?, ?, ?, ?, ?)",
                               (p.id, p.nombre, p.nivel, p.numero_estudiantes, c.id))
        for a in catalogo.aulas:
            detalles = a.equipamiento if a.es_laboratorio else a.caracteristicas
            cursor.execute("INSERT INTO espacios VALUES (?, ?, ?, ?, ?, ?)",
                           (a.id, a.nombre, a.capacidad, a.facultad.id, a.especialidad,
                            json.dumps(detalles, ensure_ascii=False)))
            cursor.executemany("INSERT INTO no_disponibilidad VALUES ('AULA', ?, ?)",
                               [(a.id, f) for f in sorted(a.disponibilidad.bloqueadas)])
        for d in catalogo.docentes:
            cursor.execute("INSERT INTO docentes VALUES (?, ?, ?, ?, ?, ?, ?)",
                           (d.id, d.nombre, d.cedula, d.email, d.facultad.id, d.carga_horaria_maxima,
                            json.dumps(d.funciones, ensure_ascii=False)))
            cursor.executemany("INSERT INTO docente_materias VALUES (?, ?)",
                               [(d.id, m) for m in sorted(d.materias_habilitadas) if catalogo.materia(m)])
            cursor.executemany("INSERT INTO no_disponibilidad VALUES ('DOCENTE', ?, ?)",
                               [(d.id, f) for f in sorted(d.disponibilidad.bloqueadas)])
            for act in d.actividades:
                curso = getattr(act, "curso", None)
                cursor.execute("INSERT INTO actividades VALUES (?, ?, ?, ?, ?, ?)",
                               (act.id, act.tipo.name, d.id, act.franja.id, curso.id if curso else None,
                                act.descripcion))

    def _leer(self) -> CatalogoAcademico:
        catalogo = CatalogoAcademico()
        consultar = self.bd.consultar
        for fila in consultar("SELECT * FROM facultades ORDER BY rowid"):
            catalogo.agregar_facultad(Facultad(fila["id"], fila["nombre"]))
        for fila in consultar("SELECT * FROM jornadas ORDER BY inicio"):
            catalogo.agregar_jornada(JornadaAcademica(fila["id"], fila["nombre"], fila["inicio"], fila["fin"],
                                                      fila["duracion"]))
        for fila in consultar("SELECT * FROM carreras ORDER BY rowid"):
            catalogo.facultad(fila["facultad_id"]).agregar_carrera(fila["id"], fila["nombre"])
        for fila in consultar("SELECT * FROM materias ORDER BY rowid"):
            catalogo.carrera(fila["carrera_id"]).agregar_materia(
                fila["id"], fila["nombre"], fila["nivel"], fila["sesiones"], TipoMateria[fila["tipo"]],
                fila["laboratorio"])
        for fila in consultar("SELECT * FROM paralelos ORDER BY rowid"):
            catalogo.carrera(fila["carrera_id"]).agregar_paralelo(fila["nombre"], fila["nivel"], fila["estudiantes"])
        bloqueos = consultar("SELECT * FROM no_disponibilidad")
        for fila in consultar("SELECT * FROM espacios ORDER BY rowid"):
            facultad = catalogo.facultad(fila["facultad_id"])
            detalles = json.loads(fila["detalles"])
            if fila["especialidad"]:
                aula = Laboratorio(fila["id"], fila["nombre"], fila["capacidad"], facultad, fila["especialidad"],
                                   detalles)
            else:
                aula = Aula(fila["id"], fila["nombre"], fila["capacidad"], facultad, detalles)
            aula.disponibilidad = _disponibilidad(bloqueos, "AULA", aula.id)
            catalogo.agregar_aula(aula)
        for fila in consultar("SELECT * FROM docentes ORDER BY rowid"):
            docente = Docente(fila["id"], fila["nombre"], fila["cedula"], fila["email"],
                              catalogo.facultad(fila["facultad_id"]), fila["carga_maxima"],
                              json.loads(fila["funciones"]))
            docente.disponibilidad = _disponibilidad(bloqueos, "DOCENTE", docente.id)
            catalogo.agregar_docente(docente)
        for fila in consultar("SELECT * FROM docente_materias"):
            catalogo.docente(fila["docente_id"]).habilitar_materias(catalogo.materia(fila["materia_id"]))
        for fila in consultar("SELECT * FROM actividades ORDER BY rowid"):
            docente, franja = catalogo.docente(fila["docente_id"]), catalogo.franja(fila["franja_id"])
            if franja is None:
                continue
            if fila["tipo"] == TipoActividad.TUTORIA.name:
                actividad = Tutoria(fila["id"], docente, franja, catalogo.curso(fila["paralelo_id"]),
                                    fila["descripcion"])
            else:
                actividad = ActividadInstitucional(fila["id"], docente, franja, TipoActividad[fila["tipo"]],
                                                   fila["descripcion"])
            docente.agregar_actividad(actividad)
        return catalogo


def _disponibilidad(bloqueos, recurso: str, recurso_id: str):
    return Disponibilidad(f["franja_id"] for f in bloqueos if f["recurso"] == recurso and f["recurso_id"] == recurso_id)


class RepositorioHorariosSQLite(RepositorioHorariosMemoria):
    def __init__(self, bd: BaseDatosSQLite, catalogo: CatalogoAcademico):
        super().__init__()
        self.bd = bd
        self.catalogo = catalogo
        for fila in bd.consultar("SELECT * FROM horarios"):
            horario = self._leer(fila)
            if horario is not None:
                super().guardar(horario)

    def guardar(self, horario):
        super().guardar(horario)
        with self.bd as cursor:
            cursor.execute("DELETE FROM sesiones WHERE carrera_id = ?", (horario.carrera.id,))
            cursor.execute("DELETE FROM horarios WHERE carrera_id = ?", (horario.carrera.id,))
            cursor.execute("INSERT INTO horarios VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (horario.carrera.id, horario.id, horario.version, horario.estado.clave, horario.estrategia,
                            _texto(horario.fecha_generacion), horario.revisado_por, _texto(horario.fecha_revision),
                            horario.observacion))
            cursor.executemany("INSERT INTO sesiones VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               [(horario.carrera.id, s.id, s.materia.id, s.docente.id, s.curso.id, s.aula.id,
                                 s.franja.id, s.especialidad_requerida) for s in horario])

    def eliminar(self, carrera_id):
        super().eliminar(carrera_id)
        with self.bd as cursor:
            cursor.execute("DELETE FROM sesiones WHERE carrera_id = ?", (carrera_id,))
            cursor.execute("DELETE FROM horarios WHERE carrera_id = ?", (carrera_id,))

    def _leer(self, fila) -> Horario | None:
        c = self.catalogo
        carrera = c.carrera(fila["carrera_id"])
        if carrera is None:
            return None
        sesiones = []
        for s in self.bd.consultar("SELECT * FROM sesiones WHERE carrera_id = ? ORDER BY id", (carrera.id,)):
            partes = (c.materia(s["materia_id"]), c.docente(s["docente_id"]), c.curso(s["paralelo_id"]),
                      c.aula(s["aula_id"]), c.franja(s["franja_id"]))
            if None in partes:
                return None
            sesiones.append(SesionClase(s["id"], *partes, s["especialidad"]))
        return Horario.reconstruir(fila["id"], carrera, sesiones, _fecha(fila["fecha_generacion"]), fila["version"],
                                   EstadoHorario.desde_clave(fila["estado"]), fila["estrategia"],
                                   fila["revisado_por"], _fecha(fila["fecha_revision"]), fila["observacion"])


class RepositorioUsuariosSQLite(RepositorioUsuariosMemoria):
    def __init__(self, bd: BaseDatosSQLite, reconstruir: Callable[[dict], Usuario]):
        super().__init__()
        self.bd = bd
        for fila in bd.consultar("SELECT * FROM usuarios ORDER BY rowid"):
            super().guardar(reconstruir(dict(fila)))

    def guardar(self, usuario):
        super().guardar(usuario)
        sal, hash_ = usuario.credencial.exportar()
        with self.bd as cursor:
            cursor.execute("INSERT OR REPLACE INTO usuarios VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                           (usuario.id, usuario.CLAVE, usuario.nombre, usuario.nombre_usuario, usuario.email, sal,
                            hash_, json.dumps(usuario.datos_extra())))

    def eliminar(self, usuario_id):
        super().eliminar(usuario_id)
        with self.bd as cursor:
            cursor.execute("DELETE FROM usuarios WHERE id = ?", (usuario_id,))


class RepositorioRestriccionesSQLite(RepositorioRestriccionesMemoria):
    def __init__(self, bd: BaseDatosSQLite):
        super().__init__()
        self.bd = bd
        self._configuracion = [{"clase": f["clase"], "id": f["id"], "prioridad": f["prioridad"],
                                "activa": bool(f["activa"]), "parametros": json.loads(f["parametros"])}
                               for f in bd.consultar("SELECT * FROM restricciones ORDER BY id")]

    def guardar(self, restricciones):
        super().guardar(restricciones)
        with self.bd as cursor:
            cursor.execute("DELETE FROM restricciones")
            cursor.executemany("INSERT INTO restricciones VALUES (?, ?, ?, ?, ?)",
                               [(d["id"], d["clase"], d["prioridad"], int(d["activa"]),
                                 json.dumps(d["parametros"], ensure_ascii=False)) for d in self._configuracion])


class RepositorioEventosSQLite(RepositorioEventosMemoria):
    def __init__(self, bd: BaseDatosSQLite):
        super().__init__()
        self.bd = bd
        self._registros = [RegistroBitacora(_fecha(f["fecha"]), f["tipo"], f["carrera_id"], f["usuario"], f["detalle"])
                           for f in bd.consultar("SELECT * FROM bitacora ORDER BY id")]

    def registrar(self, registro):
        super().registrar(registro)
        with self.bd as cursor:
            cursor.execute("INSERT INTO bitacora (fecha, tipo, carrera_id, usuario, detalle) VALUES (?, ?, ?, ?, ?)",
                           (_texto(registro.fecha), registro.tipo, registro.carrera_id, registro.usuario,
                            registro.detalle))


class RepositorioNotificacionesSQLite(RepositorioNotificacionesMemoria):
    def __init__(self, bd: BaseDatosSQLite):
        super().__init__()
        self.bd = bd
        self._notificaciones = [Notificacion(f["id"], f["usuario_id"], _fecha(f["fecha"]), f["mensaje"], bool(f["leida"]))
                                for f in bd.consultar("SELECT * FROM notificaciones ORDER BY id")]

    def agregar(self, notificacion):
        with self.bd as cursor:
            cursor.execute("INSERT INTO notificaciones (usuario_id, fecha, mensaje, leida) VALUES (?, ?, ?, ?)",
                           (notificacion.usuario_id, _texto(notificacion.fecha), notificacion.mensaje,
                            int(notificacion.leida)))
            notificacion.id = cursor.lastrowid
        super().agregar(notificacion)

    def marcar_leidas(self, usuario_id):
        super().marcar_leidas(usuario_id)
        with self.bd as cursor:
            cursor.execute("UPDATE notificaciones SET leida = 1 WHERE usuario_id = ?", (usuario_id,))
