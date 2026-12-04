import tempfile
import unittest
from pathlib import Path

from datos.constructor import ConstructorCatalogo, DirectorUniversidad
from modelos.academico import Facultad
from modelos.espacios import Laboratorio
from modelos.fabricas_espacios import FabricaEspacios, FabricaGenerica, FabricaInformatica, obtener_fabrica
from modelos.usuarios import DirectorCarrera, UsuarioDocente
from presentadores.gestion import PresentadorCrud
from reglas.estrategias import ESTRATEGIAS, EstrategiaDistribucion
from reglas.restricciones import ConjuntoRestricciones, Restriccion, RestriccionFranjaBloqueada
from servicios.comandos import Comando, ComandoModificarSesion, HistorialComandos
from servicios.eventos import Evento, Notificador, Observador, TipoEvento
from servicios.exportacion import AdaptadorHorario, Exportador, ExportadorCSV, ExportadorHTML, FuenteTabular
from servicios.generador import GeneradorHorarios
from servicios.usuarios import CreadorUsuarios
from pruebas.apoyo import PruebaAcadema


class PruebasCreacionales(PruebaAcadema):
    def test_factory_method_cada_creador_construye_su_usuario(self):
        creadores = self.fachada.gestion().usuarios.creadores
        director = creadores.por_rol("Director de carrera").construir("U90", "Dir", "dir.nuevo", "d@u.ec", "clave123",
                                                                      {"facultad": "FCQ"})
        docente = creadores.por_rol("Docente").construir("U91", "Doc", "doc.nuevo", "d@u.ec", "clave123",
                                                         {"docente": "FCQ-D1"})
        self.assertIsInstance(director, DirectorCarrera)
        self.assertEqual(director.facultad_asignada.id, "FCQ")
        self.assertIsInstance(docente, UsuarioDocente)
        with self.assertRaises(ValueError):
            creadores.por_rol("Docente").construir("U92", "Doc", "doc.otro", "d@u.ec", "clave123", {})
        with self.assertRaises(TypeError):
            CreadorUsuarios()

    def test_abstract_factory_crea_la_familia_de_cada_facultad(self):
        informatica = obtener_fabrica(self.catalogo.facultad("FCI"))
        medicina = obtener_fabrica(self.catalogo.facultad("FCM"))
        self.assertIsInstance(informatica, FabricaInformatica)
        laboratorio = medicina.crear_laboratorio("X1", "Lab", 30, "Anatomía")
        self.assertIsInstance(laboratorio, Laboratorio)
        self.assertTrue(laboratorio.equipamiento)
        with self.assertRaises(ValueError):
            medicina.crear_laboratorio("X2", "Lab", 30, "Cómputo")
        self.assertIsInstance(obtener_fabrica(Facultad("FCA", "Agropecuaria")), FabricaGenerica)
        with self.assertRaises(TypeError):
            FabricaEspacios(Facultad("FCA", "Agropecuaria"))

    def test_builder_arma_el_catalogo_paso_a_paso(self):
        constructor = ConstructorCatalogo()
        DirectorUniversidad().construir_demo(constructor)
        catalogo = constructor.obtener_resultado()
        self.assertEqual([f.id for f in catalogo.facultades], ["FCI", "FCM", "FCQ"])
        for carrera in catalogo.carreras:
            self.assertEqual([m.nombre for m in carrera.materias], [f"Materia {n}" for n in range(1, 6)])
            self.assertEqual(sorted(p.nombre for p in carrera.paralelos), ["A", "B"])
        for facultad in catalogo.facultades:
            self.assertTrue(any(a.es_laboratorio for a in catalogo.aulas_de(facultad)))
        constructor.reiniciar()
        self.assertEqual(constructor.obtener_resultado().facultades, [])


class PruebasEstructurales(PruebaAcadema):
    def test_facade_protege_la_gestion(self):
        self.entrar("consulta")
        with self.assertRaises(PermissionError):
            self.fachada.gestion()

    def test_proxy_revisa_permisos_antes_de_delegar(self):
        horario = self.generar("SOF")
        self.entrar("director.fci")
        with self.assertRaises(PermissionError):
            self.fachada.generar(self.carrera("SOF"))
        with self.assertRaises(PermissionError):
            self.fachada.enviar_a_revision(horario)
        self.entrar("director.fcm")
        with self.assertRaises(PermissionError):
            self.fachada.descartar(self.carrera("SOF"))

    def test_adapter_y_template_method_en_la_exportacion(self):
        horario = self.aprobar("SOF")
        fuente = AdaptadorHorario(horario)
        self.assertIsInstance(fuente, FuenteTabular)
        self.assertEqual(len(fuente.filas()), len(horario))
        with tempfile.TemporaryDirectory() as carpeta:
            csv = ExportadorCSV().exportar(fuente, Path(carpeta) / "horario")
            html = ExportadorHTML().exportar(fuente, Path(carpeta) / "horario.html")
            self.assertEqual(csv.suffix, ".csv")
            self.assertIn("Paralelo;", csv.read_text(encoding="utf-8-sig"))
            self.assertIn("<table", html.read_text(encoding="utf-8"))
        with self.assertRaises(TypeError):
            Exportador()

    def test_composite_trata_igual_una_regla_y_un_grupo(self):
        horario = self.generar("MED")
        sesion = next(iter(horario))
        bloqueo = RestriccionFranjaBloqueada(99, "MED", [sesion.franja.id], "Prueba")
        interno = ConjuntoRestricciones("Interno", [bloqueo])
        externo = ConjuntoRestricciones("Externo", [interno])
        self.assertIsInstance(externo, Restriccion)
        self.assertEqual(externo.hojas(), [bloqueo])
        self.assertIn("Prueba", externo.validar(sesion, list(horario)))
        bloqueo.activa = False
        self.assertIsNone(externo.validar(sesion, list(horario)))


class PruebasComportamiento(PruebaAcadema):
    def test_observer_avisa_a_todos_los_suscriptores(self):
        class Espia(Observador):
            def __init__(self):
                self.eventos = []

            def actualizar(self, evento):
                self.eventos.append(evento)

        notificador, espia = Notificador(), Espia()
        notificador.suscribir(espia)
        evento = Evento(TipoEvento.GENERADO, self.carrera("SOF"), "Admin")
        notificador.notificar(evento)
        notificador.desuscribir(espia)
        notificador.notificar(evento)
        self.assertEqual(espia.eventos, [evento])

    def test_strategy_todas_las_estrategias_generan_sin_conflictos(self):
        for estrategia in ESTRATEGIAS:
            for carrera in ("SOF", "MED", "QUI"):
                with self.subTest(estrategia=estrategia.nombre, carrera=carrera):
                    horario = self.generar(carrera, estrategia.nombre)
                    self.assertEqual(horario.estrategia, estrategia.nombre)
                    self.assertEqual(self.fachada.conflictos(horario), [])
                    self.fachada.descartar(horario.carrera)

    def test_strategy_compacta_usa_menos_dias(self):
        def dias(horario):
            paralelo = horario.carrera.paralelos[0]
            return len({s.franja.dia for s in paralelo.consultar_horario(horario)})

        equilibrada = dias(self.generar("SOF", "Equilibrada"))
        compacta = dias(self.generar("SOF", "Compacta"))
        self.assertLessEqual(compacta, equilibrada)

    def test_inyeccion_por_propiedad_valida_la_estrategia(self):
        generador = GeneradorHorarios(self.catalogo, ConjuntoRestricciones("Vacío"))
        generador.estrategia = ESTRATEGIAS[1]
        self.assertIs(generador.estrategia, ESTRATEGIAS[1])
        with self.assertRaises(TypeError):
            generador.estrategia = "Compacta"
        with self.assertRaises(TypeError):
            EstrategiaDistribucion()

    def test_command_permite_deshacer(self):
        horario = self.generar("SOF")
        sesion = next(iter(horario))
        original = (sesion.franja, sesion.aula, sesion.docente)
        destino = next(f for f in self.catalogo.franjas if f != sesion.franja)
        historial = HistorialComandos()
        historial.ejecutar(ComandoModificarSesion(horario, sesion, destino, sesion.aula, sesion.docente))
        self.assertEqual(sesion.franja, destino)
        self.assertTrue(historial.puede_deshacer)
        historial.deshacer()
        self.assertEqual((sesion.franja, sesion.aula, sesion.docente), original)
        self.assertIsNone(historial.deshacer())
        with self.assertRaises(TypeError):
            Comando()

    def test_template_method_en_los_presentadores_crud(self):
        with self.assertRaises(TypeError):
            PresentadorCrud(None, self.fachada)


if __name__ == "__main__":
    unittest.main()
