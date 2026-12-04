import unittest

from modelos.academico import Carrera, CursoParalelo, Docente, Facultad, Materia, TipoMateria
from modelos.actividades import ActividadDocente, ActividadInstitucional, TipoActividad, Tutoria
from modelos.base import Consultable, Entidad, Prototipo
from modelos.disponibilidad import Disponibilidad
from modelos.espacios import Aula, Laboratorio
from modelos.estados import (EstadoAprobado, EstadoBorrador, EstadoHorario, EstadoPendiente, EstadoRechazado,
                             TransicionInvalida)
from modelos.horario import Horario
from modelos.tiempo import Dia, JornadaAcademica
from modelos.usuarios import (Administrador, Credencial, DirectorCarrera, Usuario, UsuarioConsulta,
                              UsuarioDocente)
from pruebas.apoyo import PruebaAcadema


class PruebasAbstraccion(unittest.TestCase):
    def test_clases_abstractas_no_se_pueden_instanciar(self):
        for clase in (Entidad, Consultable, Prototipo, Usuario, ActividadDocente, EstadoHorario):
            with self.subTest(clase=clase.__name__), self.assertRaises(TypeError):
                clase()

    def test_id_es_de_solo_lectura(self):
        facultad = Facultad("FCI", "Facultad de Ciencias Informáticas")
        with self.assertRaises(AttributeError):
            facultad.id = "OTRO"

    def test_texto_vacio_no_es_valido(self):
        with self.assertRaises(ValueError):
            Facultad("FCX", "   ")


class PruebasEncapsulamiento(unittest.TestCase):
    def setUp(self):
        self.facultad = Facultad("FCI", "Facultad de Ciencias Informáticas")
        self.carrera = self.facultad.agregar_carrera("SOF", "Software")

    def test_setters_validan_los_datos(self):
        casos = [
            lambda: Docente("D1", "Ana", "123", "ana@uleam.edu.ec", self.facultad, 20),
            lambda: Docente("D1", "Ana", "1300000001", "correo-malo", self.facultad, 20),
            lambda: Docente("D1", "Ana", "1300000001", "ana@uleam.edu.ec", self.facultad, 60),
            lambda: Aula("A1", "Aula", 0, self.facultad),
            lambda: self.carrera.agregar_materia("M1", "Materia", 11, 2, TipoMateria.TEORICA),
            lambda: self.carrera.agregar_paralelo("A", 1, 0),
            lambda: self.carrera.agregar_paralelo("C", 1, 30),
        ]
        for i, caso in enumerate(casos):
            with self.subTest(caso=i), self.assertRaises(ValueError):
                caso()

    def test_la_contrasena_solo_se_guarda_como_hash(self):
        usuario = Administrador("U1", "Admin", "admin", "a@b.ec", "secreta1")
        self.assertFalse(hasattr(usuario, "contrasena"))
        self.assertTrue(usuario.verificar_contrasena("secreta1"))
        self.assertFalse(usuario.verificar_contrasena("otra"))
        sal, hash_ = usuario.credencial.exportar()
        self.assertNotIn("secreta1", sal + hash_)

    def test_misma_contrasena_produce_hashes_distintos(self):
        a, b = Credencial.crear("clave123"), Credencial.crear("clave123")
        self.assertNotEqual(a.exportar(), b.exportar())
        self.assertTrue(Credencial.desde_hex(*a.exportar()).verificar("clave123"))

    def test_materia_teorico_practica_exige_laboratorio(self):
        with self.assertRaises(ValueError):
            self.carrera.agregar_materia("M1", "Materia", 1, 3, TipoMateria.TEORICO_PRACTICA)
        materia = self.carrera.agregar_materia("M1", "Materia", 1, 3, TipoMateria.TEORICO_PRACTICA, "Cómputo")
        self.assertEqual(materia.definir_requisitos_espacio(), [None, None, "Cómputo"])

    def test_composicion_facultad_carrera(self):
        self.assertIs(self.carrera.facultad, self.facultad)
        self.assertIn(self.carrera, list(self.facultad))
        with self.assertRaises(ValueError):
            self.facultad.agregar_carrera("SOF", "Repetida")

    def test_disponibilidad_es_un_componente_reutilizable(self):
        jornada = JornadaAcademica("J1", "Matutina", "07:00", "13:00")
        franja = jornada.franjas[0]
        disponibilidad = Disponibilidad()
        self.assertTrue(disponibilidad.esta_disponible(franja))
        self.assertFalse(disponibilidad.alternar(franja))
        self.assertEqual(len(disponibilidad), 1)


class PruebasTiempo(unittest.TestCase):
    def test_jornada_calcula_sus_franjas(self):
        jornada = JornadaAcademica("J1", "Matutina", "07:00", "13:00", 2)
        self.assertEqual(len(jornada.franjas), 3 * len(Dia))
        self.assertEqual(jornada.franjas[0].id, "LUN-07")

    def test_jornada_rechaza_horas_invalidas(self):
        with self.assertRaises(ValueError):
            JornadaAcademica("J1", "Matutina", "13:00", "07:00")
        with self.assertRaises(ValueError):
            JornadaAcademica("J1", "Matutina", "07:30", "13:00")

    def test_franjas_se_ordenan_por_dia_y_hora(self):
        jornada = JornadaAcademica("J1", "Matutina", "07:00", "11:00")
        franjas = jornada.franjas
        self.assertEqual(sorted(reversed(franjas)), sorted(franjas))
        self.assertLess(franjas[0], franjas[-1])


class PruebasEstados(unittest.TestCase):
    def setUp(self):
        facultad = Facultad("FCI", "Informática")
        self.horario = Horario("H-SOF", facultad.agregar_carrera("SOF", "Software"))

    def test_flujo_de_estados(self):
        self.assertEqual(self.horario.estado, EstadoBorrador())
        self.horario.enviar_a_revision()
        self.assertEqual(self.horario.estado, EstadoPendiente())
        self.horario.aprobar("Director")
        self.assertEqual(self.horario.estado, EstadoAprobado())
        self.assertFalse(self.horario.editable)
        with self.assertRaises(TransicionInvalida):
            self.horario.registrar_edicion()

    def test_rechazado_vuelve_a_edicion_al_modificarse(self):
        self.horario.enviar_a_revision()
        with self.assertRaises(ValueError):
            self.horario.rechazar("Director", " ")
        self.horario.rechazar("Director", "Corregir")
        self.assertEqual(self.horario.estado, EstadoRechazado())
        self.horario.registrar_edicion()
        self.assertEqual(self.horario.estado, EstadoBorrador())

    def test_estado_se_reconstruye_desde_su_clave(self):
        for estado in (EstadoBorrador(), EstadoPendiente(), EstadoAprobado(), EstadoRechazado()):
            self.assertEqual(EstadoHorario.desde_clave(estado.clave), estado)

    def test_borrador_no_se_puede_aprobar(self):
        with self.assertRaises(TransicionInvalida):
            self.horario.aprobar("Director")


class PruebasHerenciaPolimorfismo(PruebaAcadema):
    def test_laboratorio_hereda_de_aula_y_redefine_requisitos(self):
        aula = next(a for a in self.catalogo.aulas if not a.es_laboratorio)
        laboratorio = next(a for a in self.catalogo.aulas if isinstance(a, Laboratorio))
        self.assertIsInstance(laboratorio, Aula)
        self.assertTrue(aula.cumple_requisitos(30, None))
        self.assertFalse(aula.cumple_requisitos(30, laboratorio.especialidad))
        self.assertTrue(laboratorio.cumple_requisitos(30, laboratorio.especialidad))
        self.assertFalse(laboratorio.cumple_requisitos(30, None))

    def test_tutoria_amplia_la_compatibilidad_con_super(self):
        horario = self.generar("SOF")
        tutoria = next(a for a in self.catalogo.actividades if isinstance(a, Tutoria))
        sesion = next(s for s in horario if s.curso == tutoria.curso and s.docente != tutoria.docente)
        copia = sesion.clonar()
        copia.franja = tutoria.franja
        self.assertFalse(tutoria.verificar_compatibilidad(copia))
        institucional = next(a for a in self.catalogo.actividades if isinstance(a, ActividadInstitucional))
        self.assertTrue(institucional.verificar_compatibilidad(copia))

    def test_actividad_institucional_no_acepta_tutoria(self):
        docente = self.catalogo.docentes[0]
        with self.assertRaises(ValueError):
            ActividadInstitucional("X", docente, self.catalogo.franjas[0], TipoActividad.TUTORIA)

    def test_consultable_responde_igual_en_todas_las_entidades(self):
        horario = self.generar("SOF")
        sesion = next(iter(horario))
        for entidad in (sesion.docente, sesion.aula, sesion.materia, sesion.curso, horario.carrera):
            with self.subTest(entidad=type(entidad).__name__):
                self.assertIsInstance(entidad, Consultable)
                sesiones = entidad.consultar_horario(horario)
                self.assertIn(sesion, sesiones)
                self.assertTrue(all(entidad.participa_en(s) for s in sesiones))

    def test_sobrecarga_de_sesiones_de(self):
        horario = self.generar("SOF")
        sesion = next(iter(horario))
        self.assertEqual(horario.sesiones_de(sesion.docente), sesion.docente.consultar_horario(horario))
        self.assertTrue(all(s.franja.dia is Dia.LUNES for s in horario.sesiones_de(Dia.LUNES)))
        self.assertTrue(all(s.franja == sesion.franja for s in horario.sesiones_de(sesion.franja)))
        with self.assertRaises(TypeError):
            horario.sesiones_de("texto")

    def test_operadores_sobrecargados(self):
        horario = self.generar("SOF")
        carrera = horario.carrera
        self.assertEqual(len(horario), 22)
        self.assertIn(carrera.materias[0], carrera)
        self.assertIn(next(iter(horario)), horario)
        self.assertEqual(carrera, self.catalogo.carrera("SOF"))

    def test_prototype_crea_una_version_independiente(self):
        horario = self.aprobar("SOF")
        copia = horario.clonar()
        self.assertEqual(copia.version, horario.version + 1)
        self.assertEqual(copia.estado, EstadoBorrador())
        self.assertEqual(len(copia), len(horario))
        self.assertTrue(all(a is not b for a, b in zip(copia, horario)))


class PruebasRoles(PruebaAcadema):
    def test_cada_rol_responde_a_su_manera(self):
        horario = self.generar("SOF")
        usuarios = {u.nombre_usuario: u for u in self.fachada.gestion().usuarios.listar()}
        admin, director, otro_director = usuarios["admin"], usuarios["director.fci"], usuarios["director.fcm"]
        docente, estudiante = usuarios["docente.perez"], usuarios["consulta"]
        self.assertIsInstance(director, DirectorCarrera)
        self.assertIsInstance(docente, UsuarioConsulta)
        self.assertIsInstance(docente, UsuarioDocente)

        self.assertTrue(admin.puede_generar() and admin.puede_modificar(horario) and admin.puede_gestionar_catalogo())
        self.assertFalse(director.puede_generar() or director.puede_consultar(horario))
        self.assertFalse(estudiante.puede_consultar(horario) or docente.puede_consultar(horario))

        horario.enviar_a_revision()
        self.assertTrue(director.puede_aprobar(horario) and director.puede_modificar(horario))
        self.assertFalse(otro_director.puede_ver(horario.carrera) or otro_director.puede_aprobar(horario))
        self.assertFalse(admin.puede_aprobar(horario) or admin.puede_modificar(horario))

        horario.aprobar("Director")
        self.assertTrue(estudiante.puede_consultar(horario) and docente.puede_exportar(horario))
        self.assertFalse(usuarios["docente.loor"].puede_ver(horario.carrera))
        self.assertEqual(docente.docente_asociado, self.catalogo.docente("FCI-D1"))
        self.assertIsNone(estudiante.docente_asociado)


if __name__ == "__main__":
    unittest.main()
