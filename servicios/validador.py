from __future__ import annotations

from modelos.horario import Conflicto, Horario, SesionClase
from reglas.restricciones import Restriccion


class ValidadorHorarios:
    def __init__(self, restricciones: Restriccion):
        self.restricciones = restricciones

    @property
    def reglas_activas(self) -> list[Restriccion]:
        return [r for r in self.restricciones.hojas() if r.activa]

    def detectar_conflictos(self, horario: Horario, otras_sesiones=()) -> list[Conflicto]:
        todas: list[SesionClase] = list(horario) + list(otras_sesiones)
        conflictos: dict[tuple[str, str], Conflicto] = {}

        def registrar(tipo: str, descripcion: str, prioridad: int, sesion: SesionClase | None = None):
            clave = (tipo, descripcion)
            if clave not in conflictos:
                conflictos[clave] = Conflicto(len(conflictos) + 1, tipo, descripcion, prioridad)
            if sesion is not None:
                conflictos[clave].sesiones_involucradas.append(sesion)

        for sesion in horario:
            for restriccion in self.reglas_activas:
                if problema := restriccion.validar(sesion, todas):
                    registrar(restriccion.tipo, problema, restriccion.prioridad, sesion)
        for problema in self._verificar_plan(horario):
            registrar("Plan de estudios", problema, 1)
        return sorted(conflictos.values(), key=lambda c: (c.prioridad, c.id))

    def validar(self, horario: Horario, otras_sesiones=()) -> bool:
        return not any(c.es_grave for c in self.detectar_conflictos(horario, otras_sesiones))

    def evaluar_sesion(self, sesion: SesionClase, sesiones: list[SesionClase]) -> list[tuple[Restriccion, str]]:
        return [(r, problema) for r in self.reglas_activas if (problema := r.validar(sesion, sesiones))]

    # Revisa que cada paralelo tenga todas las sesiones de su plan de estudios
    @staticmethod
    def _verificar_plan(horario: Horario) -> list[str]:
        problemas = []
        carrera = horario.carrera
        for sesion in horario:
            if sesion.materia not in carrera or sesion.curso not in carrera:
                problemas.append(f"{sesion.materia.nombre} (paralelo {sesion.curso.nombre}) ya no forma parte del plan")
        for curso in carrera.paralelos:
            for materia in carrera.materias_de_nivel(curso.nivel):
                requeridas = materia.sesiones_semanales
                ubicadas = sum(1 for s in horario if s.curso == curso and s.materia == materia)
                if ubicadas < requeridas:
                    problemas.append(f"Faltan {requeridas - ubicadas} sesión(es) de {materia.nombre} "
                                     f"en el paralelo {curso.nombre}")
                elif ubicadas > requeridas:
                    problemas.append(f"{materia.nombre} tiene {ubicadas - requeridas} sesión(es) de más "
                                     f"en el paralelo {curso.nombre}")
        return problemas
