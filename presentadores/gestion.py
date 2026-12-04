from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from modelos.academico import Docente, TipoMateria
from modelos.actividades import TipoActividad, Tutoria
from modelos.estados import TransicionInvalida
from presentadores.contratos import VistaCrud
from presentadores.modelos_vista import Campo
from reglas.restricciones import RestriccionFranjaBloqueada
from servicios.fachada import FachadaAcadema

ERRORES = (ValueError, PermissionError, KeyError, TransicionInvalida)
NINGUNO = "Ninguno"


def entero(datos: dict, campo: str, etiqueta: str) -> int:
    try:
        return int(str(datos.get(campo, "")).strip())
    except ValueError:
        raise ValueError(f"{etiqueta} debe ser un número entero") from None


def elegir(opciones: dict, datos: dict, campo: str, etiqueta: str):
    valor = opciones.get(datos.get(campo, ""))
    if valor is None:
        raise ValueError(f"Seleccione {etiqueta}")
    return valor


# Template Method: iniciar/agregar/editar/eliminar son fijos y cada pestaña completa los pasos abstractos
class PresentadorCrud(ABC):
    tipo_vista = "crud"
    singular = ""
    columnas: list[tuple[str, int]] = []
    acciones_extra: list[tuple[str, str]] = []

    def __init__(self, vista: VistaCrud, fachada: FachadaAcadema):
        self.vista = vista
        self.fachada = fachada
        self.catalogo = fachada.catalogo
        self.gestion = fachada.gestion()
        self._filtro = ""
        self._elementos: dict[str, object] = {}

    def iniciar(self) -> None:
        filtros = self.filtros()
        if self._filtro not in filtros:
            self._filtro = filtros[0] if filtros else ""
        self.vista.configurar(self.columnas, filtros, self._filtro, self.acciones_extra)
        self.refrescar()

    def refrescar(self) -> None:
        self._elementos = {self.clave(e): e for e in self.elementos()}
        self.vista.mostrar_filas([(clave, self.fila(e)) for clave, e in self._elementos.items()])

    def filtrar(self, filtro: str) -> None:
        self._filtro = filtro
        self.refrescar()

    def agregar(self) -> None:
        try:
            campos = self.campos(None)
        except ERRORES as error:
            self.vista.mostrar_error(str(error))
            return
        self.vista.abrir_formulario(f"Registrar {self.singular}", campos, self.valores(None),
                                    lambda datos: self._ejecutar(lambda: self.crear(datos)))

    def editar(self, clave: str) -> None:
        elemento = self._elementos.get(clave)
        if elemento is None:
            return
        try:
            self.validar_edicion(elemento)
        except ERRORES as error:
            self.vista.mostrar_error(str(error))
            return
        self.vista.abrir_formulario(f"Editar {self.singular}", self.campos(elemento), self.valores(elemento),
                                    lambda datos: self._ejecutar(lambda: self.actualizar(elemento, datos)))

    def eliminar(self, clave: str) -> None:
        elemento = self._elementos.get(clave)
        if elemento is None:
            return
        if self.vista.confirmar(f"Eliminar {self.singular}", f"¿Desea eliminar «{self.nombre_de(elemento)}»?"):
            if error := self._ejecutar(lambda: self.borrar(elemento)):
                self.vista.mostrar_error(error)

    def accion_extra(self, accion: str, clave: str) -> None:
        elemento = self._elementos.get(clave)
        if elemento is not None:
            if error := self._ejecutar(lambda: self.ejecutar_extra(accion, elemento)):
                self.vista.mostrar_error(error)

    def _ejecutar(self, operacion: Callable[[], object]) -> str | None:
        try:
            operacion()
        except ERRORES as error:
            return str(error)
        self.refrescar()
        return None

    def filtros(self) -> list[str]:
        return []

    def valores(self, elemento) -> dict:
        return {}

    def clave(self, elemento) -> str:
        return elemento.id

    def nombre_de(self, elemento) -> str:
        return elemento.nombre

    def validar_edicion(self, elemento) -> None:
        pass

    def ejecutar_extra(self, accion: str, elemento) -> None:
        raise ValueError(f"Acción no disponible: {accion}")

    @abstractmethod
    def elementos(self) -> list: ...

    @abstractmethod
    def fila(self, elemento) -> list[str]: ...

    @abstractmethod
    def campos(self, elemento) -> list[Campo]: ...

    @abstractmethod
    def crear(self, datos: dict) -> None: ...

    @abstractmethod
    def actualizar(self, elemento, datos: dict) -> None: ...

    @abstractmethod
    def borrar(self, elemento) -> None: ...


class FiltroFacultad(PresentadorCrud, ABC):
    def _facultades(self) -> dict:
        return {f.nombre: f for f in self.catalogo.facultades}

    def filtros(self) -> list[str]:
        return list(self._facultades())

    @property
    def facultad(self):
        return self._facultades()[self._filtro]


class FiltroCarrera(PresentadorCrud, ABC):
    def _carreras(self) -> dict:
        return {f"{c.nombre} ({c.facultad.id})": c for c in self.catalogo.carreras}

    def filtros(self) -> list[str]:
        return list(self._carreras())

    @property
    def carrera(self):
        carrera = self._carreras().get(self._filtro)
        if carrera is None:
            raise ValueError("Primero registre una carrera")
        return carrera

    def elementos(self) -> list:
        carrera = self._carreras().get(self._filtro)
        return self.elementos_de(carrera) if carrera is not None else []

    @abstractmethod
    def elementos_de(self, carrera) -> list: ...


class PresentadorCarreras(PresentadorCrud):
    singular = "carrera"
    columnas = [("Código", 80), ("Carrera", 260), ("Facultad", 260), ("Materias", 80), ("Paralelos", 80)]

    def elementos(self):
        return self.catalogo.carreras

    def fila(self, c):
        return [c.id, c.nombre, c.facultad.nombre, str(len(c.materias)), str(len(c.paralelos))]

    def campos(self, c):
        nombre = Campo("nombre", "Nombre de la carrera")
        if c is not None:
            return [nombre]
        return [Campo("facultad", "Facultad", "opcion", [f.nombre for f in self.catalogo.facultades]), nombre]

    def valores(self, c):
        return {"nombre": c.nombre} if c is not None else {}

    def crear(self, datos):
        facultad = elegir({f.nombre: f for f in self.catalogo.facultades}, datos, "facultad", "la facultad")
        self.gestion.catalogo.agregar_carrera(facultad, datos["nombre"])

    def actualizar(self, c, datos):
        self.gestion.catalogo.editar_carrera(c, datos["nombre"])

    def borrar(self, c):
        self.gestion.catalogo.eliminar_carrera(c)


class PresentadorMaterias(FiltroCarrera):
    singular = "materia"
    columnas = [("Código", 90), ("Materia", 200), ("Nivel", 60), ("Tipo", 130), ("Sesiones/sem.", 100),
                ("Laboratorio", 150)]

    def elementos_de(self, carrera):
        return list(carrera.materias)

    def fila(self, m):
        return [m.id, m.nombre, str(m.nivel), m.tipo.value, str(m.sesiones_semanales),
                m.especialidad_laboratorio or "-"]

    def _laboratorios(self) -> list[str]:
        facultad = self.carrera.facultad
        return [NINGUNO, *sorted({a.especialidad for a in self.catalogo.aulas_de(facultad) if a.es_laboratorio})]

    def campos(self, m):
        return [Campo("nombre", "Nombre"), Campo("nivel", "Nivel", "numero"),
                Campo("sesiones", "Sesiones semanales", "numero", ayuda="De 1 a 5 sesiones de 2 horas"),
                Campo("tipo", "Tipo", "opcion", [t.value for t in TipoMateria]),
                Campo("laboratorio", "Laboratorio", "opcion", self._laboratorios(),
                      "Obligatorio en materias prácticas o teórico-prácticas")]

    def valores(self, m):
        if m is None:
            return {"nivel": "1", "sesiones": "2", "tipo": TipoMateria.TEORICA.value, "laboratorio": NINGUNO}
        return {"nombre": m.nombre, "nivel": str(m.nivel), "sesiones": str(m.sesiones_semanales),
                "tipo": m.tipo.value, "laboratorio": m.especialidad_laboratorio or NINGUNO}

    @staticmethod
    def _datos(datos):
        tipo = TipoMateria(datos["tipo"])
        laboratorio = None if datos.get("laboratorio") in ("", NINGUNO) else datos["laboratorio"]
        return (datos["nombre"], entero(datos, "nivel", "El nivel"), entero(datos, "sesiones", "Las sesiones"),
                tipo, laboratorio)

    def crear(self, datos):
        self.gestion.catalogo.agregar_materia(self.carrera, *self._datos(datos))

    def actualizar(self, m, datos):
        self.gestion.catalogo.editar_materia(m, *self._datos(datos))

    def borrar(self, m):
        self.gestion.catalogo.eliminar_materia(m)


class PresentadorParalelos(FiltroCarrera):
    singular = "paralelo"
    columnas = [("Código", 110), ("Nivel", 70), ("Paralelo", 80), ("Estudiantes", 100), ("Carrera", 220)]

    def elementos_de(self, carrera):
        return sorted(carrera.paralelos, key=lambda p: (p.nivel, p.nombre))

    def fila(self, p):
        return [p.id, str(p.nivel), p.nombre, str(p.numero_estudiantes), p.carrera.nombre]

    def nombre_de(self, p):
        return f"{p} de {p.carrera.nombre}"

    def campos(self, p):
        estudiantes = Campo("estudiantes", "Número de estudiantes", "numero")
        if p is not None:
            return [estudiantes]
        return [Campo("nombre", "Paralelo", "opcion", list(self.carrera.PARALELOS_PERMITIDOS)),
                Campo("nivel", "Nivel", "numero"), estudiantes]

    def valores(self, p):
        if p is None:
            return {"nombre": "A", "nivel": "1", "estudiantes": "30"}
        return {"estudiantes": str(p.numero_estudiantes)}

    def crear(self, datos):
        self.gestion.catalogo.agregar_paralelo(self.carrera, datos["nombre"], entero(datos, "nivel", "El nivel"),
                                               entero(datos, "estudiantes", "El número de estudiantes"))

    def actualizar(self, p, datos):
        self.gestion.catalogo.editar_paralelo(p, entero(datos, "estudiantes", "El número de estudiantes"))

    def borrar(self, p):
        self.gestion.catalogo.eliminar_paralelo(p)


class PresentadorDocentes(FiltroFacultad):
    singular = "docente"
    columnas = [("Código", 70), ("Docente", 160), ("Cédula", 100), ("Carga máx.", 80), ("Materias", 400),
                ("Funciones", 220)]

    def elementos(self):
        return self.catalogo.docentes_de(self.facultad) if self._filtro else []

    def _materias(self) -> dict:
        return {f"{m.nombre} ({m.carrera.id})": m for m in self.catalogo.materias_de(self.facultad)}

    def fila(self, d):
        materias = [n for n, m in self._materias().items() if d.puede_dictar(m)]
        return [d.id, d.nombre, d.cedula, f"{d.carga_horaria_maxima} h", ", ".join(materias) or "-",
                ", ".join(d.funciones)]

    def campos(self, d):
        return [Campo("nombre", "Nombre completo"), Campo("cedula", "Cédula", ayuda="10 dígitos"),
                Campo("email", "Correo"), Campo("carga", "Carga horaria máxima", "numero", ayuda="Horas semanales"),
                Campo("funciones", "Funciones", "multiple", list(Docente.FUNCIONES)),
                Campo("materias", "Materias que puede dictar", "multiple", list(self._materias()))]

    def valores(self, d):
        if d is None:
            return {"carga": "16", "funciones": ["Docencia"], "materias": []}
        return {"nombre": d.nombre, "cedula": d.cedula, "email": d.email, "carga": str(d.carga_horaria_maxima),
                "funciones": list(d.funciones),
                "materias": [n for n, m in self._materias().items() if d.puede_dictar(m)]}

    def _datos(self, datos):
        materias = self._materias()
        return (datos["nombre"], datos["cedula"], datos["email"], entero(datos, "carga", "La carga horaria"),
                datos.get("funciones", []), [materias[n] for n in datos.get("materias", []) if n in materias])

    def crear(self, datos):
        self.gestion.catalogo.agregar_docente(self.facultad, *self._datos(datos))

    def actualizar(self, d, datos):
        self.gestion.catalogo.editar_docente(d, *self._datos(datos))

    def borrar(self, d):
        self.gestion.catalogo.eliminar_docente(d)


class PresentadorEspacios(FiltroFacultad):
    singular = "espacio"
    columnas = [("Código", 80), ("Nombre", 210), ("Tipo", 100), ("Capacidad", 80), ("Especialidad", 150),
                ("Equipamiento / características", 280)]
    TIPOS = ("Aula", "Laboratorio")

    def elementos(self):
        return self.catalogo.aulas_de(self.facultad) if self._filtro else []

    def fila(self, a):
        detalle = getattr(a, "equipamiento", None) or a.caracteristicas
        return [a.id, a.nombre, self.TIPOS[a.es_laboratorio], str(a.capacidad), a.especialidad or "-",
                ", ".join(detalle) or "-"]

    def campos(self, a):
        comunes = [Campo("nombre", "Nombre"), Campo("capacidad", "Capacidad", "numero")]
        if a is not None:
            return comunes
        return [Campo("tipo", "Tipo de espacio", "opcion", list(self.TIPOS)), *comunes,
                Campo("especialidad", "Especialidad", "opcion",
                      list(self.gestion.catalogo.especialidades(self.facultad)), "Solo para laboratorios")]

    def valores(self, a):
        if a is None:
            especialidades = self.gestion.catalogo.especialidades(self.facultad)
            return {"tipo": "Aula", "capacidad": "40", "especialidad": especialidades[0] if especialidades else ""}
        return {"nombre": a.nombre, "capacidad": str(a.capacidad)}

    def crear(self, datos):
        es_laboratorio = datos.get("tipo") == "Laboratorio"
        self.gestion.catalogo.agregar_espacio(self.facultad, es_laboratorio, datos["nombre"],
                                              entero(datos, "capacidad", "La capacidad"),
                                              datos.get("especialidad") if es_laboratorio else None)

    def actualizar(self, a, datos):
        self.gestion.catalogo.editar_espacio(a, datos["nombre"], entero(datos, "capacidad", "La capacidad"))

    def borrar(self, a):
        self.gestion.catalogo.eliminar_espacio(a)


class PresentadorJornadas(PresentadorCrud):
    singular = "jornada"
    columnas = [("Código", 70), ("Jornada", 180), ("Inicio", 80), ("Fin", 80), ("Duración franja", 110),
                ("Franjas por día", 110)]

    def elementos(self):
        return self.catalogo.jornadas

    def fila(self, j):
        return [j.id, j.nombre, j.hora_inicio, j.hora_fin, f"{j.duracion_franja} h", str(len(j.franjas) // 5)]

    def campos(self, j):
        return [Campo("nombre", "Nombre"), Campo("inicio", "Hora de inicio", ayuda="Formato HH:00, ej. 07:00"),
                Campo("fin", "Hora de fin", ayuda="Formato HH:00, ej. 13:00"),
                Campo("duracion", "Duración de cada franja", "numero", ayuda="Horas")]

    def valores(self, j):
        if j is None:
            return {"duracion": "2"}
        return {"nombre": j.nombre, "inicio": j.hora_inicio, "fin": j.hora_fin, "duracion": str(j.duracion_franja)}

    def _datos(self, datos):
        return datos["nombre"], datos["inicio"], datos["fin"], entero(datos, "duracion", "La duración")

    def crear(self, datos):
        self.gestion.catalogo.agregar_jornada(*self._datos(datos))

    def actualizar(self, j, datos):
        self.gestion.catalogo.editar_jornada(j, *self._datos(datos))

    def borrar(self, j):
        self.gestion.catalogo.eliminar_jornada(j)


class PresentadorActividades(FiltroFacultad):
    singular = "actividad"
    columnas = [("Código", 70), ("Docente", 190), ("Tipo", 110), ("Franja", 170), ("Paralelo", 170),
                ("Descripción", 230)]

    def elementos(self):
        if not self._filtro:
            return []
        return sorted((a for a in self.catalogo.actividades if a.docente.facultad == self.facultad),
                      key=lambda a: (a.docente.nombre, a.franja))

    def fila(self, a):
        curso = f"{a.curso.carrera.id} · {a.curso}" if isinstance(a, Tutoria) else "-"
        return [a.id, a.docente.nombre, a.tipo.value, str(a.franja), curso, a.descripcion]

    def nombre_de(self, a):
        return a.describir()

    def _docentes(self) -> dict:
        return {d.nombre: d for d in self.catalogo.docentes_de(self.facultad)}

    def _franjas(self) -> dict:
        return {str(f): f for f in self.catalogo.franjas}

    def _paralelos(self) -> dict:
        return {f"{p.carrera.nombre} · {p}": p for c in self.facultad for p in c.paralelos}

    def campos(self, a):
        return [Campo("docente", "Docente", "opcion", list(self._docentes())),
                Campo("tipo", "Tipo", "opcion", [t.value for t in TipoActividad]),
                Campo("franja", "Franja", "opcion", list(self._franjas())),
                Campo("paralelo", "Paralelo", "opcion", [NINGUNO, *self._paralelos()], "Solo para tutorías"),
                Campo("descripcion", "Descripción")]

    def valores(self, a):
        if a is None:
            return {"tipo": TipoActividad.TUTORIA.value, "paralelo": NINGUNO}
        curso = next((n for n, p in self._paralelos().items() if isinstance(a, Tutoria) and p == a.curso), NINGUNO)
        return {"docente": a.docente.nombre, "tipo": a.tipo.value, "franja": str(a.franja), "paralelo": curso,
                "descripcion": a.descripcion}

    def _datos(self, datos):
        tipo = TipoActividad(datos["tipo"])
        franja = elegir(self._franjas(), datos, "franja", "la franja")
        curso = self._paralelos().get(datos.get("paralelo")) if tipo is TipoActividad.TUTORIA else None
        return tipo, franja, curso, datos.get("descripcion", "")

    def crear(self, datos):
        docente = elegir(self._docentes(), datos, "docente", "el docente")
        self.gestion.catalogo.agregar_actividad(docente, *self._datos(datos))

    def actualizar(self, a, datos):
        docente = elegir(self._docentes(), datos, "docente", "el docente")
        if docente != a.docente:
            raise ValueError("No se puede cambiar el docente; elimine la actividad y regístrela de nuevo")
        self.gestion.catalogo.editar_actividad(a, *self._datos(datos))

    def borrar(self, a):
        self.gestion.catalogo.eliminar_actividad(a)


class PresentadorRestricciones(PresentadorCrud):
    singular = "bloqueo de franjas"
    columnas = [("ID", 40), ("Regla", 200), ("Descripción", 430), ("Prioridad", 110), ("Estado", 90)]
    acciones_extra = [("alternar", "Activar / desactivar"), ("prioridad", "Cambiar prioridad")]

    def elementos(self):
        return self.gestion.restricciones.listar()

    def clave(self, r):
        return str(r.id)

    def nombre_de(self, r):
        return r.descripcion

    def fila(self, r):
        return [str(r.id), r.tipo, r.descripcion, "Obligatoria" if r.es_obligatoria else "Deseable",
                "Activa" if r.activa else "Inactiva"]

    def _carreras(self) -> dict:
        return {f"{c.nombre} ({c.facultad.id})": c for c in self.catalogo.carreras}

    def _franjas(self) -> dict:
        return {str(f): f for f in self.catalogo.franjas}

    def validar_edicion(self, r):
        if not isinstance(r, RestriccionFranjaBloqueada):
            raise ValueError("Las reglas institucionales no se editan: puede activarlas, desactivarlas o cambiar "
                             "su prioridad")

    def campos(self, r):
        return [Campo("carrera", "Carrera", "opcion", list(self._carreras())),
                Campo("franjas", "Franjas sin clases", "multiple", list(self._franjas())),
                Campo("motivo", "Motivo")]

    def valores(self, r):
        if r is None:
            return {"franjas": []}
        carrera = next((n for n, c in self._carreras().items() if c.id == r.carrera_id), "")
        return {"carrera": carrera, "franjas": [n for n, f in self._franjas().items() if f.id in r.franjas],
                "motivo": r.motivo}

    def _datos(self, datos):
        franjas = self._franjas()
        return (elegir(self._carreras(), datos, "carrera", "la carrera"),
                [franjas[n] for n in datos.get("franjas", []) if n in franjas], datos.get("motivo", ""))

    def crear(self, datos):
        self.gestion.restricciones.agregar_bloqueo(*self._datos(datos))

    def actualizar(self, r, datos):
        self.gestion.restricciones.editar_bloqueo(r, *self._datos(datos))

    def borrar(self, r):
        self.gestion.restricciones.eliminar(r)

    def ejecutar_extra(self, accion, r):
        if accion == "alternar":
            self.gestion.restricciones.alternar_activa(r)
        elif accion == "prioridad":
            self.gestion.restricciones.cambiar_prioridad(r)
        else:
            super().ejecutar_extra(accion, r)


class PresentadorUsuarios(PresentadorCrud):
    singular = "usuario"
    columnas = [("Usuario", 140), ("Nombre", 200), ("Rol", 140), ("Alcance", 200), ("Correo", 220)]
    acciones_extra = [("contrasena", "Restablecer contraseña")]

    def elementos(self):
        return sorted(self.gestion.usuarios.listar(), key=lambda u: (u.rol, u.nombre_usuario))

    def nombre_de(self, u):
        return u.nombre_usuario

    def fila(self, u):
        return [u.nombre_usuario, u.nombre, u.rol, u.alcance, u.email]

    def _facultades(self) -> dict:
        return {f.nombre: f.id for f in self.catalogo.facultades}

    def _docentes(self) -> dict:
        return {f"{d.nombre} ({d.facultad.id})": d.id for d in self.catalogo.docentes}

    def campos(self, u):
        comunes = [Campo("nombre", "Nombre completo"), Campo("email", "Correo")]
        if u is not None:
            return comunes
        return [Campo("rol", "Rol", "opcion", [c.rol for c in self.gestion.usuarios.roles]), *comunes,
                Campo("usuario", "Nombre de usuario"), Campo("contrasena", "Contraseña", "contrasena",
                                                             ayuda="Mínimo 6 caracteres"),
                Campo("facultad", "Facultad", "opcion", [NINGUNO, *self._facultades()], "Solo para directores"),
                Campo("docente", "Docente", "opcion", [NINGUNO, *self._docentes()], "Solo para docentes")]

    def valores(self, u):
        if u is None:
            return {"rol": "Estudiante", "facultad": NINGUNO, "docente": NINGUNO}
        return {"nombre": u.nombre, "email": u.email}

    def crear(self, datos):
        extra = {"facultad": self._facultades().get(datos.get("facultad"), ""),
                 "docente": self._docentes().get(datos.get("docente"), "")}
        self.gestion.usuarios.registrar(datos["rol"], datos["nombre"], datos["usuario"], datos["email"],
                                        datos.get("contrasena", ""), extra)

    def actualizar(self, u, datos):
        self.gestion.usuarios.actualizar(u, datos["nombre"], datos["email"])

    def borrar(self, u):
        self.gestion.usuarios.eliminar(u, self.fachada.usuario)

    def accion_extra(self, accion, clave):
        usuario = self._elementos.get(clave)
        if accion != "contrasena" or usuario is None:
            return
        self.vista.abrir_formulario(f"Restablecer contraseña de {usuario.nombre_usuario}",
                                    [Campo("contrasena", "Nueva contraseña", "contrasena",
                                           ayuda="Mínimo 6 caracteres")], {},
                                    lambda datos: self._ejecutar(lambda: self.gestion.usuarios.restablecer_contrasena(
                                        usuario, datos.get("contrasena", ""))))
