# ACADEMA · Proyecto final

**Sistema Automatizado para la Planificación y Optimización de Horarios Académicos**
Programación Orientada a Objetos · ULEAM · Periodo 2026-2

Academa registra la información académica de tres facultades (materias, docentes, paralelos, aulas,
laboratorios, jornadas, disponibilidad, tutorías y restricciones), genera automáticamente horarios sin
conflictos, permite que el administrador los ajuste a mano y envía cada propuesta al director de carrera
de la facultad para que la apruebe o la rechace. Los horarios aprobados se consultan por docente,
paralelo, materia, espacio o carrera y se exportan para uso institucional.

Arquitectura **MVP** (Modelo · Vista · Presentador) con Tkinter, base de datos **SQLite** y 13 patrones de
diseño. El detalle técnico está en [INFORME.md](INFORME.md).

---

## Cómo ejecutarlo

Requisitos: **Python 3.10 o superior**. No usa librerías externas (Tkinter y SQLite vienen con Python).

```bash
python main.py
```

Si `python` no se reconoce en Windows, con uv también funciona: `uv run main.py`.

La primera vez se crea la base de datos `datos/academa.db` con los datos de ejemplo. Para empezar de cero,
cierre el programa y borre ese archivo.

Pruebas automáticas (67 pruebas, usan repositorios en memoria y no tocan la base de datos):

```bash
python -m unittest discover -s pruebas -t .
```

## Usuarios de prueba

| Usuario | Contraseña | Rol | Qué puede hacer |
|---|---|---|---|
| `admin` | `admin123` | Administrador | Gestionar toda la información académica y los usuarios, generar y regenerar horarios, modificarlos a mano, deshacer cambios, enviarlos a aprobación, crear nuevas versiones y descartarlos |
| `director.fci` | `informatica123` | Director de carrera (FCI) | Revisar los horarios de su facultad, modificarlos mientras están pendientes, aprobarlos o rechazarlos confirmando con su contraseña |
| `director.fcm` | `medicina123` | Director de carrera (FCM) | Lo mismo para Ciencias Médicas |
| `director.fcq` | `quimica123` | Director de carrera (FCQ) | Lo mismo para Ciencias Químicas |
| `docente.perez` | `docente123` | Docente (FCI) | Ver los horarios aprobados de su facultad; se abre directamente su propio horario |
| `docente.loor` | `docente123` | Docente (FCM) | Igual, con su horario de Medicina |
| `docente.delgado` | `docente123` | Docente (FCQ) | Igual, con su horario de Química |
| `consulta` | `consulta123` | Estudiante | Ver y exportar solo horarios aprobados |

Las contraseñas se guardan como hash PBKDF2-SHA256 con sal, nunca en texto plano. Cada usuario puede cambiar
la suya con el botón **Contraseña**; el administrador puede restablecerlas desde **Gestión académica → Usuarios**.

## Guion de demostración

1. Ingrese como `admin`. Abra **Gestión académica** y recorra las pestañas: materias, docentes, disponibilidad
   (clic en una franja para bloquearla), actividades y tutorías, espacios, jornadas, restricciones y usuarios.
2. Cierre la gestión, elija **Ingeniería en Software** y presione **Generar horario**. Elija una estrategia
   (Equilibrada, Compacta o Prioriza mañanas).
3. Cambie **Ver horario de:** para consultar por paralelo, docente, espacio o materia. Las franjas grises
   son tutorías, actividades o horas en que el recurso no está disponible.
4. Haga **doble clic** en una clase para moverla. El diálogo verifica el cambio con todas las reglas antes de
   guardarlo. Si crea un conflicto, el indicador cambia a rojo y **Ver detalle** lo explica; **Deshacer cambio**
   lo revierte.
5. Presione **Enviar a aprobación**. Cierre sesión.
6. Ingrese como `director.fci`: verá **Notificaciones (1)** y solo la carrera de su facultad. Puede rechazar
   (con motivo obligatorio) o aprobar; en ambos casos confirma con su contraseña.
7. Ingrese como `docente.perez` o `consulta`: verá el horario aprobado y podrá **Exportar** a CSV (Excel) o
   HTML imprimible. Las carreras sin aprobar no muestran su horario.
8. Como `admin`, en un horario aprobado use **Crear nueva versión** para ajustarlo y volver a enviarlo, y
   **Historial** para ver la bitácora de la carrera.

## Funcionalidades del documento ACADEMA2 y dónde están

| # | Requisito | En el sistema |
|---|---|---|
| 1 | Registro y administración de materias | Gestión académica → Materias (nivel, sesiones, tipo, laboratorio) |
| 2 | Registro y administración de docentes | Gestión académica → Docentes (cédula, correo, carga máxima, funciones, materias que dicta) |
| 3 | Registro de cursos y paralelos | Gestión → Carreras y Paralelos (A y B por nivel) |
| 4 | Registro y clasificación de aulas | Gestión → Espacios (aula o laboratorio, capacidad) |
| 5 | Registro de laboratorios | Gestión → Espacios, tipo Laboratorio con la especialidad de su facultad |
| 6 | Configuración de jornadas y franjas | Gestión → Jornadas (inicio, fin y duración de franja) |
| 7 | Disponibilidad de docentes | Gestión → Disponibilidad |
| 8 | Disponibilidad de aulas | Gestión → Disponibilidad |
| 9 | Tutorías y otras actividades | Gestión → Actividades (tutoría, investigación, vinculación, gestión) |
| 10 | Configuración de restricciones | Gestión → Restricciones (activar, prioridad, bloqueos de franjas por carrera) |
| 11 | Generación automática | Botones **Generar horario** y **Generar todos los horarios** |
| 12 | Detección de conflictos | Indicador de validación y **Ver detalle** |
| 13 | Validación | No se puede enviar ni aprobar con conflictos obligatorios |
| 14 | Revisión y modificación manual | Doble clic en una clase, con evaluación previa y deshacer |
| 15 | Regeneración tras cambios | **Regenerar** y **Crear nueva versión** |
| 16 | Consulta por docente, paralelo, materia, aula o carrera | Selector **Ver horario de:** y árbol de carreras |
| 17 | Visualización organizada | Tabla semanal con colores por materia, recesos y leyenda |
| 18 | Preparación para uso institucional | **Exportar** a CSV y HTML (solo horarios aprobados) |

Conflictos que se detectan: docente en dos actividades a la vez, aula con dos grupos en el mismo período,
paralelo con dos materias simultáneas, tutoría que coincide con una clase, docente fuera de su
disponibilidad, espacio que no cumple capacidad o tipo, carga horaria excedida, franjas bloqueadas por la
carrera y plan de estudios incompleto.

## Datos de ejemplo

- **3 facultades:** Ciencias Informáticas (Ingeniería en Software), Ciencias Médicas (Medicina) y Ciencias
  Químicas (Química). Cada carrera tiene Materia 1 a Materia 5 y los paralelos A y B del nivel 1.
- **Jornadas:** matutina 07:00–13:00 y vespertina 14:00–18:00, con franjas de 2 horas.
- **Espacios:** cada facultad tiene sus aulas y su juego de laboratorios (Cómputo; Anatomía y Simulación
  clínica; Química).
- **Docentes:** 4 por facultad, con disponibilidades distintas, tutorías y actividades institucionales.
- **Restricción de carrera:** Medicina no programa clases el viernes por la tarde (prácticas hospitalarias).

## Estructura

```
Academa/
├── main.py              raíz de composición: crea los objetos e inyecta las dependencias
├── modelos/             clases del dominio (Entidad, Docente, Aula, Horario, Usuario, estados...)
├── reglas/              restricciones (Composite) y estrategias de distribución (Strategy)
├── servicios/           generador, validador, gestor, fachada, proxy, comandos, observadores...
├── repositorios/        interfaces, implementación en memoria y SQLite
├── datos/               constructor del catálogo de ejemplo (Builder) y datos semilla
├── presentadores/       contratos MVP, presentadores y modelos de vista (sin Tkinter)
├── vistas/              ventanas Tkinter que implementan los contratos
├── pruebas/             pruebas automáticas con unittest
└── docs/                diagrama de clases (draw.io)
```

## Documentación

- [INFORME.md](INFORME.md): informe técnico con POO, herencia, SOLID, patrones, MVP y base de datos.
- [SOLID.md](SOLID.md): guía de los cinco principios con ejemplos del código.
- [MVP.md](MVP.md): por qué se eligió MVP y cómo quedó implementado.
- [docs/Academa_Diagrama_de_Clases.drawio](docs/Academa_Diagrama_de_Clases.drawio): diagrama de clases
  completo (se abre en [diagrams.net](https://app.diagrams.net)), con una página por capa.
