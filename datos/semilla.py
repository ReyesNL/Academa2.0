from __future__ import annotations

from datos.constructor import ConstructorCatalogo, DirectorUniversidad
from modelos.catalogo import CatalogoAcademico
from reglas.restricciones import (Restriccion, RestriccionActividadesDocente, RestriccionCompatibilidadGrupos,
                                  RestriccionDisponibilidad, RestriccionDistribucionSemanal,
                                  RestriccionDocenteHabilitado, RestriccionEspacio, RestriccionFranjaBloqueada)
from servicios.usuarios import ServicioUsuarios


def crear_catalogo_demo() -> CatalogoAcademico:
    constructor = ConstructorCatalogo()
    DirectorUniversidad().construir_demo(constructor)
    return constructor.obtener_resultado()


def crear_restricciones_por_defecto(catalogo: CatalogoAcademico) -> list[Restriccion]:
    return [
        RestriccionDisponibilidad(1),
        RestriccionEspacio(2),
        RestriccionCompatibilidadGrupos(3),
        RestriccionDocenteHabilitado(4),
        RestriccionActividadesDocente(5, catalogo),
        RestriccionDistribucionSemanal(6),
        RestriccionFranjaBloqueada(7, "MED", ["VIE-14", "VIE-16"], "Prácticas hospitalarias"),
    ]


# Un usuario de prueba por cada rol del sistema
def crear_usuarios_demo(usuarios: ServicioUsuarios) -> None:
    registrar = usuarios.registrar
    registrar("Administrador", "Administrador del sistema", "admin", "admin@academa.edu.ec", "admin123")
    registrar("Director de carrera", "Director de Software", "director.fci", "director.fci@academa.edu.ec",
              "informatica123", {"facultad": "FCI"})
    registrar("Director de carrera", "Directora de Medicina", "director.fcm", "director.fcm@academa.edu.ec",
              "medicina123", {"facultad": "FCM"})
    registrar("Director de carrera", "Director de Química", "director.fcq", "director.fcq@academa.edu.ec",
              "quimica123", {"facultad": "FCQ"})
    registrar("Docente", "Ing. Pérez", "docente.perez", "perez@academa.edu.ec", "docente123", {"docente": "FCI-D1"})
    registrar("Docente", "Dra. Loor", "docente.loor", "loor@academa.edu.ec", "docente123", {"docente": "FCM-D2"})
    registrar("Docente", "Q.F. Delgado", "docente.delgado", "delgado@academa.edu.ec", "docente123",
              {"docente": "FCQ-D3"})
    registrar("Estudiante", "Estudiante de consulta", "consulta", "consulta@academa.edu.ec", "consulta123")
