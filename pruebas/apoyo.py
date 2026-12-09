from __future__ import annotations

import unittest

from main import construir_aplicacion, repositorios_memoria

CLAVES = {
    "admin": "admin123",
    "director.fci": "informatica123",
    "director.fcm": "medicina123",
    "director.fcq": "quimica123",
    "docente.perez": "docente123",
    "docente.loor": "docente123",
    "docente.delgado": "docente123",
    "consulta": "consulta123",
}


# Clase base: cada prueba arranca con datos en memoria y el admin conectado
class PruebaAcadema(unittest.TestCase):
    def setUp(self):
        self.fachada = construir_aplicacion(repositorios_memoria())
        self.catalogo = self.fachada.catalogo
        self.entrar("admin")

    def entrar(self, usuario: str):
        self.fachada.cerrar_sesion()
        return self.fachada.iniciar_sesion(usuario, CLAVES[usuario])

    def carrera(self, id: str):
        return self.catalogo.carrera(id)

    def generar(self, id: str = "SOF", estrategia: str | None = None):
        self.entrar("admin")
        return self.fachada.generar(self.carrera(id), estrategia=estrategia)

    def aprobar(self, id: str = "SOF"):
        horario = self.generar(id)
        self.fachada.enviar_a_revision(horario)
        director = f"director.{self.carrera(id).facultad.id.lower()}"
        self.entrar(director)
        self.fachada.aprobar(horario, "Revisado", CLAVES[director])
        return horario
