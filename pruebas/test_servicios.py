import tempfile
import unittest
from pathlib import Path

from modelos.academico import TipoMateria
from modelos.actividades import Tutoria
from modelos.estados import EstadoAprobado, EstadoBorrador, EstadoPendiente, EstadoRechazado
from modelos.tiempo import Dia
from servicios.autenticacion import CredencialesInvalidas
from pruebas.apoyo import CLAVES, PruebaAcadema


class PruebasGeneracion(PruebaAcadema):
    def test_genera_todas_las_carreras_sin_conflictos(self):
        horarios = self.fachada.generar_todos()
        self.assertEqual(len(horarios), 3)
        for horario in horarios:
            with self.subTest(carrera=horario.carrera.id):
                self.assertEqual(len(horario), 22)
                self.assertEqual(self.fachada.conflictos(horario), [])
                self.assertEqual(horario.estado, EstadoBorrador())

    def test_respeta_disponibilidad_actividades_y_bloqueos(self):
        horarios = {h.carrera.id: h for h in self.fachada.generar_todos()}
        mora, zambrano = self.catalogo.docente("FCI-D2"), self.catalogo.docente("FCI-D3")
        self.assertFalse([s for s in mora.consultar_horario(horarios["SOF"]) if s.franja.dia is Dia.VIERNES])
        self.assertTrue(all(s.franja.jornada == "Matutina" for s in zambrano.consultar_horario(horarios["SOF"])))
        self.assertFalse([s for s in horarios["MED"] if s.franja.id in ("VIE-14", "VIE-16")])
        aula_q302 = next(a for a in self.catalogo.aulas if a.nombre == "Aula Q-302")
        self.assertFalse([s for s in aula_q302.consultar_horario(horarios["QUI"])
                          if s.franja.id in ("MIE-14", "MIE-16")])
        for actividad in self.catalogo.actividades:
            horario = next(h for h in horarios.values() if h.carrera.facultad == actividad.docente.facultad)
            self.assertTrue(all(actividad.verificar_compatibilidad(s) for s in horario))

    def test_practicas_van_en_laboratorio_de_su_especialidad(self):
        horario = self.generar("MED")
        for sesion in horario:
            if sesion.requiere_laboratorio:
                self.assertEqual(sesion.aula.especialidad, sesion.especialidad_requerida)
            else:
                self.assertFalse(sesion.aula.es_laboratorio)
            self.assertLessEqual(sesion.curso.numero_estudiantes, sesion.aula.capacidad)

    def test_regenerar_tras_cambios_en_el_plan(self):
        self.generar("SOF")
        gestion = self.fachada.gestion().catalogo
        materia = gestion.agregar_materia(self.carrera("SOF"), "Materia 6", 1, 2, TipoMateria.TEORICA)
        gestion.editar_docente(self.catalogo.docente("FCI-D4"), "Ing. Cedeño", "1300000004", "cedeno@academa.edu.ec",
                               24, ["Docencia"], [self.catalogo.materia(f"SOF-M{n}") for n in (1, 2, 5)] + [materia])
        horario = self.fachada.horario_de(self.carrera("SOF"))
        self.assertTrue(any(c.tipo == "Plan de estudios" for c in self.fachada.conflictos(horario)))
        nuevo = self.fachada.generar(self.carrera("SOF"), regenerar=True)
        self.assertEqual(nuevo.version, 2)
        self.assertEqual(len(materia.consultar_horario(nuevo)), 4)
        self.assertEqual(self.fachada.conflictos(nuevo), [])


class PruebasConflictos(PruebaAcadema):
    def setUp(self):
        super().setUp()
        self.horario = self.generar("SOF")

    def evaluar(self, sesion, franja=None, aula=None, docente=None):
        return self.fachada.evaluar_cambio(self.horario, sesion.id, (franja or sesion.franja).id,
                                           (aula or sesion.aula).id, (docente or sesion.docente).id)

    def assertConflicto(self, problemas, texto):
        self.assertTrue(any(obligatoria and texto in detalle for obligatoria, detalle in problemas), problemas)

    def test_docente_en_dos_actividades_simultaneas(self):
        a, b = [s for s in self.horario if s.docente == self.catalogo.docente("FCI-D3")][:2]
        self.assertConflicto(self.evaluar(a, franja=b.franja), "tiene dos clases")

    def test_aula_asignada_a_dos_grupos(self):
        teoricas = [s for s in self.horario if not s.requiere_laboratorio]

        def libre(sesion, franja):
            return not any(s.franja == franja and (s.curso == sesion.curso or s.docente == sesion.docente)
                           for s in self.horario)

        a, b = next((a, b) for a in teoricas for b in teoricas if b.curso != a.curso and libre(a, b.franja))
        self.assertConflicto(self.evaluar(a, franja=b.franja, aula=b.aula), "ocupada dos veces")

    def test_grupo_con_dos_asignaturas_simultaneas(self):
        a = next(iter(self.horario))
        b = next(s for s in self.horario if s.curso == a.curso and s.franja != a.franja)
        self.assertConflicto(self.evaluar(a, franja=b.franja), f"paralelo {a.curso.nombre} tiene dos clases")

    def test_tutoria_coincide_con_clase(self):
        tutoria = next(a for a in self.catalogo.actividades if isinstance(a, Tutoria) and a.docente.facultad.id == "FCI")
        sesion = next(s for s in self.horario if s.docente == tutoria.docente)
        self.assertConflicto(self.evaluar(sesion, franja=tutoria.franja), "")
        self.assertTrue(any("Tutor" in d or "tutor" in d for _, d in self.evaluar(sesion, franja=tutoria.franja)))

    def test_docente_fuera_de_su_disponibilidad(self):
        mora = self.catalogo.docente("FCI-D2")
        sesion = next(s for s in self.horario if s.docente == mora)
        viernes = next(f for f in self.catalogo.franjas if f.dia is Dia.VIERNES)
        self.assertConflicto(self.evaluar(sesion, franja=viernes), "no está disponible")

    def test_espacio_que_no_cumple_los_requisitos(self):
        teorica = next(s for s in self.horario if not s.requiere_laboratorio)
        laboratorio = next(a for a in self.catalogo.aulas_de(teorica.curso.carrera.facultad) if a.es_laboratorio)
        self.assertConflicto(self.evaluar(teorica, aula=laboratorio), "laboratorio")

    def test_validacion_impide_enviar_con_conflictos(self):
        a = next(iter(self.horario))
        b = next(s for s in self.horario if s.curso == a.curso and s.franja != a.franja)
        self.fachada.modificar_sesion(self.horario, a.id, b.franja.id, a.aula.id, a.docente.id)
        self.assertTrue(any(c.es_grave for c in self.fachada.conflictos(self.horario)))
        with self.assertRaises(ValueError):
            self.fachada.enviar_a_revision(self.horario)
        self.fachada.deshacer(self.horario)
        self.assertEqual(self.fachada.conflictos(self.horario), [])
        self.fachada.enviar_a_revision(self.horario)


class PruebasFlujoAprobacion(PruebaAcadema):
    def test_flujo_completo_por_roles(self):
        horario = self.generar("SOF")
        self.fachada.enviar_a_revision(horario)
        self.assertEqual(horario.estado, EstadoPendiente())

        self.entrar("director.fci")
        self.assertEqual(self.fachada.notificaciones_pendientes(), 1)
        with self.assertRaises(CredencialesInvalidas):
            self.fachada.aprobar(horario, "", "incorrecta")
        self.fachada.rechazar(horario, "Mover Materia 1", CLAVES["director.fci"])
        self.assertEqual(horario.estado, EstadoRechazado())

        self.entrar("admin")
        self.assertEqual(self.fachada.notificaciones_pendientes(), 1)
        sesion = next(iter(horario))
        self.fachada.modificar_sesion(horario, sesion.id, sesion.franja.id, sesion.aula.id, sesion.docente.id)
        self.assertEqual(horario.estado, EstadoBorrador())
        self.fachada.enviar_a_revision(horario)

        self.entrar("director.fci")
        self.fachada.aprobar(horario, "Correcto", CLAVES["director.fci"])
        self.assertEqual(horario.estado, EstadoAprobado())
        self.assertEqual(horario.observacion, "Correcto")

        self.entrar("docente.perez")
        self.assertEqual(self.fachada.notificaciones_pendientes(), 1)
        self.entrar("docente.loor")
        self.assertEqual(self.fachada.notificaciones_pendientes(), 0)

        self.entrar("admin")
        nuevo = self.fachada.nueva_version(horario)
        self.assertEqual((nuevo.version, nuevo.estado), (2, EstadoBorrador()))
        tipos = [r.tipo for r in self.fachada.historial(self.carrera("SOF"))]
        self.assertEqual(tipos[0], "Nueva versión")
        self.assertIn("Horario aprobado", tipos)
        self.assertIn("Horario rechazado", tipos)

    def test_director_modifica_mientras_esta_pendiente(self):
        horario = self.generar("SOF")
        self.fachada.enviar_a_revision(horario)
        self.entrar("director.fci")
        sesion = next(iter(horario))
        self.fachada.modificar_sesion(horario, sesion.id, sesion.franja.id, sesion.aula.id, sesion.docente.id)
        self.assertEqual(horario.estado, EstadoPendiente())
        self.assertTrue(self.fachada.puede_deshacer(horario))

    def test_exportar_solo_horarios_aprobados(self):
        horario = self.generar("QUI")
        with tempfile.TemporaryDirectory() as carpeta:
            with self.assertRaises(PermissionError):
                self.fachada.exportar(horario, Path(carpeta) / "q.csv")
            self.aprobar("QUI")
            self.entrar("consulta")
            horario = self.fachada.horario_de(self.carrera("QUI"))
            archivo = self.fachada.exportar(horario, Path(carpeta) / "q.html")
            self.assertTrue(archivo.exists())

    def test_consulta_solo_ve_el_horario_despues_de_aprobar(self):
        horario = self.generar("SOF")
        self.fachada.enviar_a_revision(horario)
        self.assertEqual(horario.estado, EstadoPendiente())

        usuario = self.entrar("consulta")
        self.assertFalse(usuario.puede_consultar(horario))

        self.entrar("director.fci")
        self.fachada.aprobar(horario, "Revisado", CLAVES["director.fci"])
        self.assertEqual(horario.estado, EstadoAprobado())

        usuario = self.entrar("consulta")
        self.assertTrue(usuario.puede_consultar(horario))

class PruebasGestion(PruebaAcadema):
    def test_no_se_elimina_lo_que_usa_un_horario(self):
        horario = self.generar("SOF")
        gestion = self.fachada.gestion().catalogo
        sesion = next(iter(horario))
        for eliminar in (lambda: gestion.eliminar_docente(sesion.docente), lambda: gestion.eliminar_espacio(sesion.aula),
                         lambda: gestion.eliminar_materia(sesion.materia),
                         lambda: gestion.eliminar_jornada(self.catalogo.jornadas[0]),
                         lambda: gestion.eliminar_carrera(self.carrera("SOF"))):
            with self.assertRaises(ValueError):
                eliminar()

    def test_validaciones_del_catalogo(self):
        gestion = self.fachada.gestion().catalogo
        with self.assertRaises(ValueError):
            gestion.agregar_materia(self.carrera("SOF"), "Lab", 1, 2, TipoMateria.PRACTICA, "Anatomía")
        with self.assertRaises(ValueError):
            gestion.agregar_docente(self.catalogo.facultad("FCI"), "Repetido", "1300000001", "r@u.ec", 20, [], [])
        espacio = gestion.agregar_espacio(self.catalogo.facultad("FCQ"), True, "Lab. Nuevo", 30, "Química")
        self.assertEqual(espacio.id, "FCQ-E5")

    def test_usuarios_y_contrasenas(self):
        usuarios = self.fachada.gestion().usuarios
        admin = self.fachada.usuario
        with self.assertRaises(ValueError):
            usuarios.eliminar(admin, admin)
        with self.assertRaises(ValueError):
            usuarios.registrar("Estudiante", "Otro", "consulta", "c@u.ec", "clave123")
        nuevo = usuarios.registrar("Director de carrera", "Nueva directora", "directora.fci", "d@u.ec", "clave123",
                                   {"facultad": "FCI"})
        self.fachada.cambiar_contrasena("admin123", "nueva123")
        self.fachada.cerrar_sesion()
        with self.assertRaises(CredencialesInvalidas):
            self.fachada.iniciar_sesion("admin", "admin123")
        self.fachada.iniciar_sesion("admin", "nueva123")
        usuarios.eliminar(nuevo, self.fachada.usuario)
        self.assertNotIn("directora.fci", [u.nombre_usuario for u in usuarios.listar()])

    def test_restricciones_configurables(self):
        servicio = self.fachada.gestion().restricciones
        institucional = servicio.listar()[0]
        with self.assertRaises(ValueError):
            servicio.eliminar(institucional)
        servicio.alternar_activa(institucional)
        self.assertEqual(self.fachada.reglas_activas(), 6)
        servicio.alternar_activa(institucional)
        franjas = [f for f in self.catalogo.franjas if f.dia is Dia.LUNES]
        servicio.agregar_bloqueo(self.carrera("SOF"), franjas, "Asamblea")
        horario = self.generar("SOF")
        self.assertFalse(horario.sesiones_de(Dia.LUNES))


if __name__ == "__main__":
    unittest.main()
