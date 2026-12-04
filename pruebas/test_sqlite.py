import tempfile
import unittest
from pathlib import Path

from main import Repositorios, construir_aplicacion
from modelos.actividades import TipoActividad
from modelos.estados import EstadoAprobado
from repositorios.memoria import RepositorioHorariosMemoria
from repositorios.sqlite import (BaseDatosSQLite, RepositorioCatalogoSQLite, RepositorioEventosSQLite,
                                 RepositorioHorariosSQLite, RepositorioNotificacionesSQLite,
                                 RepositorioRestriccionesSQLite, RepositorioUsuariosSQLite)
from pruebas.apoyo import CLAVES


class PruebasSQLite(unittest.TestCase):
    def setUp(self):
        self.carpeta = tempfile.TemporaryDirectory()
        self.ruta = Path(self.carpeta.name) / "academa.db"
        self.bases: list[BaseDatosSQLite] = []

    def tearDown(self):
        for bd in self.bases:
            bd.cerrar()
        self.carpeta.cleanup()

    def abrir(self):
        bd = BaseDatosSQLite(self.ruta)
        self.bases.append(bd)
        repos = Repositorios(RepositorioCatalogoSQLite(bd), RepositorioRestriccionesSQLite(bd),
                             RepositorioEventosSQLite(bd), RepositorioNotificacionesSQLite(bd),
                             lambda creadores: RepositorioUsuariosSQLite(bd, creadores.reconstruir),
                             lambda catalogo: RepositorioHorariosSQLite(bd, catalogo))
        return construir_aplicacion(repos)

    def test_los_datos_se_conservan_al_reabrir(self):
        fachada = self.abrir()
        fachada.iniciar_sesion("admin", CLAVES["admin"])
        gestion = fachada.gestion()
        catalogo = fachada.catalogo
        docente = catalogo.docente("FCQ-D1")
        gestion.catalogo.alternar_disponibilidad(docente, catalogo.franja("LUN-07"))
        gestion.catalogo.agregar_actividad(docente, TipoActividad.VINCULACION, catalogo.franja("VIE-16"), None,
                                           "Feria científica")
        gestion.restricciones.alternar_activa(gestion.restricciones.listar()[5])
        horario = fachada.generar(catalogo.carrera("QUI"))
        fachada.enviar_a_revision(horario)
        fachada.cerrar_sesion()
        fachada.iniciar_sesion("director.fcq", CLAVES["director.fcq"])
        fachada.aprobar(horario, "Listo", CLAVES["director.fcq"])
        sesiones = sorted((s.materia.id, s.curso.id, s.franja.id, s.aula.id, s.docente.id) for s in horario)

        otra = self.abrir()
        otra.iniciar_sesion("admin", CLAVES["admin"])
        recuperado = otra.horario_de(otra.catalogo.carrera("QUI"))
        self.assertEqual(recuperado.estado, EstadoAprobado())
        self.assertEqual((recuperado.revisado_por, recuperado.observacion), ("Director de Química", "Listo"))
        self.assertEqual(sorted((s.materia.id, s.curso.id, s.franja.id, s.aula.id, s.docente.id) for s in recuperado),
                         sesiones)
        docente = otra.catalogo.docente("FCQ-D1")
        self.assertFalse(docente.esta_disponible(otra.catalogo.franja("LUN-07")))
        self.assertIn("Feria científica", [a.descripcion for a in docente.actividades])
        self.assertEqual(otra.reglas_activas(), 6)
        self.assertEqual(otra.notificaciones_pendientes(), 1)
        self.assertEqual(len(otra.historial(otra.catalogo.carrera("QUI"))), 3)
        self.assertEqual(len(otra.gestion().usuarios.listar()), 8)

    def test_repositorio_sqlite_sustituye_al_de_memoria(self):
        bd = BaseDatosSQLite(self.ruta)
        self.bases.append(bd)
        self.assertIsInstance(RepositorioHorariosSQLite(bd, None), RepositorioHorariosMemoria)


if __name__ == "__main__":
    unittest.main()
