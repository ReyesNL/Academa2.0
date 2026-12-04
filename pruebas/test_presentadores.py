import ast
import unittest
from pathlib import Path

from presentadores.contratos import Navegador, VistaCrud, VistaDisponibilidad, VistaLogin, VistaPanel
from presentadores.fabrica import FabricaPresentadores
from pruebas.apoyo import CLAVES, PruebaAcadema


# Vista falsa: implementa el contrato y guarda cada llamada del presentador
def vista_falsa(contrato, **respuestas):
    def metodo(nombre):
        def registrar(self, *args):
            self.llamadas.append((nombre, args))
            respuesta = respuestas.get(nombre)
            return respuesta(*args) if callable(respuesta) else respuesta
        return registrar

    clase = type(f"Falsa{contrato.__name__}", (contrato,), {n: metodo(n) for n in contrato.__abstractmethods__})
    vista = clase()
    vista.llamadas = []
    vista.ultima = lambda nombre: [a for n, a in vista.llamadas if n == nombre][-1]
    vista.veces = lambda nombre: sum(1 for n, _ in vista.llamadas if n == nombre)
    return vista


class PruebasPresentadores(PruebaAcadema):
    def setUp(self):
        super().setUp()
        self.fachada.cerrar_sesion()
        self.fabrica = FabricaPresentadores(self.fachada)
        self.navegador = vista_falsa(Navegador)

    def ingresar(self, usuario, **respuestas):
        self.fabrica.login(vista_falsa(VistaLogin), self.navegador).ingresar(usuario, CLAVES[usuario])
        vista = vista_falsa(VistaPanel, **respuestas)
        presentador = self.fabrica.panel(vista, self.navegador)
        presentador.iniciar()
        return vista, presentador

    @staticmethod
    def claves(vista):
        principales, extras = vista.ultima("mostrar_acciones")
        return [a.clave for a in principales], [a.clave for a in extras]

    def test_login_muestra_error_o_navega(self):
        vista = vista_falsa(VistaLogin)
        login = self.fabrica.login(vista, self.navegador)
        login.ingresar("admin", "mala")
        self.assertEqual(vista.ultima("mostrar_error"), ("Usuario o contraseña incorrectos",))
        self.assertEqual(vista.veces("limpiar_contrasena"), 1)
        login.ingresar("", "")
        self.assertEqual(self.navegador.veces("mostrar_panel"), 0)
        login.ingresar("admin", "admin123")
        self.assertEqual(self.navegador.veces("mostrar_panel"), 1)

    def test_acciones_del_administrador_segun_estado(self):
        vista, panel = self.ingresar("admin", elegir_estrategia="Compacta", confirmar=True)
        self.assertEqual(self.claves(vista)[0], ["generar"])
        panel.ejecutar("generar")
        self.assertEqual(self.claves(vista), (["enviar", "regenerar", "descartar"], ["historial"]))
        self.assertTrue(vista.ultima("mostrar_tabla")[0].editable)
        panel.ejecutar("enviar")
        self.assertEqual(self.claves(vista), (["regenerar", "descartar"], ["historial"]))
        self.assertEqual(vista.ultima("mostrar_estado")[1], "pendiente")

    def test_director_aprueba_con_contrasena(self):
        self.generar("SOF")
        self.fachada.enviar_a_revision(self.fachada.horario_de(self.carrera("SOF")))
        self.fachada.cerrar_sesion()
        vista, panel = self.ingresar("director.fci")
        arbol = vista.ultima("mostrar_arbol")[0]
        self.assertEqual([f.id for f in arbol], ["FCI"])
        self.assertEqual(self.claves(vista)[0], ["rechazar", "aprobar"])
        self.assertEqual(vista.ultima("mostrar_notificaciones"), (1,))
        panel.ejecutar("aprobar")
        confirmar = vista.ultima("pedir_revision")[-1]
        self.assertEqual(confirmar("", "mala"), "Contraseña incorrecta")
        self.assertIsNone(confirmar("Bien", CLAVES["director.fci"]))
        self.assertEqual(vista.ultima("mostrar_estado")[1], "aprobado")
        self.assertIn("exportar", self.claves(vista)[1])

    def test_docente_ve_su_horario_y_estudiante_no_ve_borradores(self):
        self.generar("SOF")
        self.fachada.cerrar_sesion()
        vista, _ = self.ingresar("consulta")
        self.assertEqual(vista.veces("mostrar_tabla"), 0)
        self.assertGreater(vista.veces("mostrar_mensaje"), 0)
        self.aprobar("SOF")
        self.fachada.cerrar_sesion()
        vista, _ = self.ingresar("docente.perez")
        self.assertEqual(vista.ultima("mostrar_vistas")[1], "Docente · Ing. Pérez")
        datos, _ = vista.ultima("mostrar_tabla")
        self.assertFalse(datos.editable)
        self.assertIn("Tutoría", datos.bloqueadas.values())

    def test_editar_sesion_evalua_antes_de_guardar(self):
        vista, panel = self.ingresar("admin", elegir_estrategia="Equilibrada")
        panel.ejecutar("generar")
        sesion = next(iter(panel.horario))
        panel.abrir_sesion(sesion.id)
        datos, evaluar, guardar = vista.ultima("editar_sesion")
        self.assertEqual(evaluar(datos.franja, datos.aula, datos.docente), [])
        otra = next(s for s in panel.horario if s.curso == sesion.curso and s.franja != sesion.franja)
        self.assertTrue(evaluar(otra.franja.id, datos.aula, datos.docente)[0][0])
        self.assertIsNone(guardar(otra.franja.id, datos.aula, datos.docente))
        self.assertIn("deshacer", self.claves(vista)[1])
        self.assertEqual(vista.ultima("mostrar_validacion")[1], "error")
        panel.ejecutar("deshacer")
        self.assertEqual(vista.ultima("mostrar_validacion")[1], "ok")

    def test_crud_con_template_method(self):
        self.entrar("admin")
        vista = vista_falsa(VistaCrud, confirmar=True)
        materias = self.fabrica.gestion("Materias", vista)
        materias.iniciar()
        self.assertEqual(len(vista.ultima("mostrar_filas")[0]), 5)
        materias.agregar()
        _, campos, valores, guardar = vista.ultima("abrir_formulario")
        self.assertIn("laboratorio", [c.nombre for c in campos])
        self.assertIn("laboratorios", guardar({**valores, "nombre": "Materia 6", "tipo": "Práctica"}))
        self.assertIsNone(guardar({**valores, "nombre": "Materia 6", "tipo": "Práctica", "laboratorio": "Cómputo"}))
        self.assertEqual(len(vista.ultima("mostrar_filas")[0]), 6)
        materias.eliminar("SOF-M6")
        self.assertEqual(len(vista.ultima("mostrar_filas")[0]), 5)

        restricciones = self.fabrica.gestion("Restricciones", vista_falsa(VistaCrud))
        restricciones.iniciar()
        restricciones.editar("1")
        self.assertIn("no se editan", restricciones.vista.ultima("mostrar_error")[0])

    def test_disponibilidad_alterna_franjas(self):
        self.entrar("admin")
        vista = vista_falsa(VistaDisponibilidad)
        presentador = self.fabrica.gestion("Disponibilidad", vista)
        presentador.iniciar()
        presentador.seleccionar("Docente · Ing. Pérez (FCI)")
        self.assertEqual(vista.ultima("mostrar_grilla")[2][(3, 3)][1], "actividad")
        presentador.alternar(3, 3)
        self.assertIn("actividad", vista.ultima("mostrar_error")[0])
        presentador.alternar(0, 0)
        self.assertEqual(vista.ultima("mostrar_grilla")[2][(0, 0)][1], "bloqueada")
        self.assertFalse(self.catalogo.docente("FCI-D1").esta_disponible(self.catalogo.franja("LUN-07")))

    def test_pestanas_de_gestion(self):
        nombres = [n for n, _ in self.fabrica.pestanas_gestion]
        self.assertEqual(nombres[:4], ["Carreras", "Materias", "Paralelos", "Docentes"])
        self.assertIn(("Disponibilidad", "disponibilidad"), self.fabrica.pestanas_gestion)


class PruebasArquitectura(unittest.TestCase):
    def test_las_vistas_no_conocen_modelos_ni_servicios(self):
        for archivo in (Path(__file__).resolve().parent.parent / "vistas").glob("*.py"):
            arbol = ast.parse(archivo.read_text(encoding="utf-8"))
            modulos = [n.module for n in ast.walk(arbol) if isinstance(n, ast.ImportFrom) and n.module]
            for modulo in modulos:
                with self.subTest(archivo=archivo.name, modulo=modulo):
                    self.assertFalse(modulo.startswith(("modelos", "servicios", "repositorios", "reglas")))


if __name__ == "__main__":
    unittest.main()
