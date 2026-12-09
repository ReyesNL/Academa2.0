# Informe técnico · ACADEMA (proyecto final)

**Sistema Automatizado para la Planificación y Optimización de Horarios Académicos**
Programación Orientada a Objetos · ULEAM · Periodo 2026-2

Este informe explica cómo está construido el sistema y dónde se aplica cada tema de la unidad: fundamentos
de POO, herencia y polimorfismo con clases abstractas e interfaces, principios SOLID, patrones de diseño
(creacionales, estructurales y de comportamiento), inyección de dependencias y la arquitectura MVP. Para
ejecutar el programa y ver los usuarios de prueba, consulte el [README](README.md).

## Índice

1. [Qué hace el sistema](#1-qué-hace-el-sistema)
2. [Arquitectura general (MVP)](#2-arquitectura-general-mvp)
3. [Diagrama de clases](#3-diagrama-de-clases)
4. [Fundamentos de POO](#4-fundamentos-de-poo)
5. [Herencia, polimorfismo, clases abstractas e interfaces](#5-herencia-polimorfismo-clases-abstractas-e-interfaces)
6. [Principios SOLID](#6-principios-solid)
7. [Patrones de diseño](#7-patrones-de-diseño)
8. [Inyección de dependencias](#8-inyección-de-dependencias)
9. [Funcionamiento del sistema](#9-funcionamiento-del-sistema)
10. [Base de datos](#10-base-de-datos)
11. [Pruebas automáticas](#11-pruebas-automáticas)
12. [Cumplimiento de la rúbrica](#12-cumplimiento-de-la-rúbrica)
13. [Limitaciones y mejoras posibles](#13-limitaciones-y-mejoras-posibles)

---

## 1. Qué hace el sistema

Academa cubre las 18 funcionalidades del documento ACADEMA2 (la tabla completa está en el README):

- **Registro de la información académica:** facultades, carreras, materias (teóricas, prácticas o
  teórico-prácticas), paralelos A y B, docentes con su carga máxima y las materias que dictan, aulas,
  laboratorios por especialidad, jornadas y franjas, disponibilidad de docentes y espacios, tutorías y
  actividades institucionales, y restricciones configurables.
- **Generación automática** de un horario por carrera, sin cruces y respetando todas las reglas
  obligatorias, con tres estrategias de distribución.
- **Detección de conflictos y validación** antes de enviar o aprobar.
- **Revisión y modificación manual** con verificación previa de cada cambio y opción de deshacer.
- **Flujo de aprobación:** el administrador envía la propuesta; el director de carrera de la facultad la
  aprueba o la rechaza con observación y confirmando su contraseña.
- **Regeneración y nuevas versiones** cuando cambian los datos.
- **Consulta** por paralelo, docente, espacio, materia o carrera, y **exportación** a CSV y HTML.
- **Notificaciones y bitácora** de cada acción.

Datos del primer avance que se mantienen: 3 facultades (FCI, FCM, FCQ), Materia 1 a Materia 5, paralelos A y
B, un juego de laboratorios por facultad, inicio de sesión, el administrador genera y el director de cada
facultad aprueba o rechaza.

## 2. Arquitectura general (MVP)

```
┌─────────────────────────── vistas/ (Tkinter) ───────────────────────────┐
│ VentanaPrincipal · PantallaLogin · PanelPrincipal · VentanaGestion ...  │
└──────────────▲───────────────────────────────────┬──────────────────────┘
   mostrar_...()│ (contratos de presentadores/contratos.py)   │ eventos (clics)
┌──────────────┴──────── presentadores/ (sin Tkinter) ▼──────────────────────┐
│ PresentadorLogin · PresentadorPanel · PresentadorCrud (9 hijas) · ...    │
└──────────────────────────────────┬───────────────────────────────────────┘
                                   │ usa una sola clase
┌──────────────────────────────────▼─────── servicios/ ────────────────────┐
│ FachadaAcadema → ProxyGestorHorarios → GestorHorarios → Generador, Validador │
│ ServicioAutenticacion · ServicioCatalogo · ServicioUsuarios · Exportación  │
└──────────────────────────────────┬───────────────────────────────────────┘
          ┌────────────────────────┼─────────────────────────┐
┌─────────▼────────┐   ┌───────────▼──────────┐   ┌───────────▼──────────┐
│ modelos/         │   │ reglas/              │   │ repositorios/        │
│ dominio y estados│   │ restricciones y      │   │ interfaces, memoria  │
│                  │   │ estrategias          │   │ y SQLite             │
└──────────────────┘   └──────────────────────┘   └──────────────────────┘
```

- **Modelo** (`modelos/`, `reglas/`, `servicios/`, `repositorios/`): no importa nada de Tkinter.
- **Presentador** (`presentadores/`): decide qué ve cada usuario, qué texto va en cada celda, qué botones
  aparecen y qué mensaje mostrar. Solo conoce **contratos** abstractos de la vista (`VistaPanel`,
  `VistaCrud`, `VistaLogin`, `VistaDisponibilidad`, `Navegador`) y le entrega datos ya preparados
  (`DatosTabla`, `CeldaSesion`, `Accion`, `Campo`...).
- **Vista** (`vistas/`): ventanas Tkinter **pasivas**. Implementan los contratos, dibujan lo que reciben y
  avisan los clics. Una prueba automática verifica que ningún archivo de `vistas/` importe modelos,
  servicios, reglas o repositorios.
- **`main.py`** es la **raíz de composición**: crea todos los objetos concretos y los inyecta.

Recorrido de un clic, por ejemplo **Aprobar horario**:

1. `PanelPrincipal` llama `presentador.ejecutar("aprobar")`.
2. `PresentadorPanel` pide a la vista el diálogo de revisión (`vista.pedir_revision(...)`).
3. Al confirmar, el presentador llama `fachada.aprobar(horario, observacion, contrasena)`.
4. `FachadaAcadema` confirma la identidad y delega en `ProxyGestorHorarios`, que verifica
   `usuario.puede_aprobar(horario)`.
5. `GestorHorarios` valida que no haya conflictos graves, cambia el estado (`EstadoPendiente →
   EstadoAprobado`), guarda en SQLite y notifica a los observadores (bitácora y notificaciones).
6. El presentador refresca la vista con el nuevo estado.

La comparación entre MVC, MVP y MVVM y la justificación de la elección están en [MVP.md](MVP.md).

## 3. Diagrama de clases

El diagrama completo está en [docs/Academa_Diagrama_de_Clases.drawio](docs/Academa_Diagrama_de_Clases.drawio)
(se abre con [diagrams.net](https://app.diagrams.net)). Tiene unas 160 clases organizadas en cuatro páginas:
dominio, reglas y servicios, persistencia y datos, y MVP. Las clases abstractas aparecen en cursiva con
«abstract»; la herencia hacia `Entidad`, `Consultable` y `Prototipo` se indica dentro de cada clase para no
llenar el diagrama de flechas.

Vista resumida del dominio:

```mermaid
classDiagram
    direction LR
    class Entidad {
        <<abstract>>
        -id
        +nombre
        +describir()*
        +__eq__()
        +__hash__()
    }
    class Consultable {
        <<abstract>>
        +participa_en(sesion)*
        +consultar_horario(horario)
    }
    class Prototipo {
        <<abstract>>
        +clonar()*
    }
    Entidad <|-- Facultad
    Entidad <|-- Carrera
    Entidad <|-- Materia
    Entidad <|-- CursoParalelo
    Entidad <|-- Docente
    Entidad <|-- Aula
    Entidad <|-- ActividadDocente
    Entidad <|-- Usuario
    Consultable <|.. Carrera
    Consultable <|.. Materia
    Consultable <|.. CursoParalelo
    Consultable <|.. Docente
    Consultable <|.. Aula
    Aula <|-- Laboratorio
    ActividadDocente <|-- Tutoria
    ActividadDocente <|-- ActividadInstitucional
    Facultad *-- "*" Carrera
    Carrera *-- "*" Materia
    Carrera *-- "*" CursoParalelo
    Docente *-- Disponibilidad
    Aula *-- Disponibilidad
    Docente o-- "*" ActividadDocente
    Prototipo <|.. Horario
    Prototipo <|.. SesionClase
    Horario *-- "*" SesionClase
    Horario --> EstadoHorario
    SesionClase --> Materia
    SesionClase --> Docente
    SesionClase --> CursoParalelo
    SesionClase --> Aula
    SesionClase --> FranjaHoraria
    EstadoHorario <|-- EstadoBorrador
    EstadoHorario <|-- EstadoPendiente
    EstadoHorario <|-- EstadoAprobado
    EstadoHorario <|-- EstadoRechazado
    Usuario <|-- Administrador
    Usuario <|-- DirectorCarrera
    Usuario <|-- UsuarioConsulta
    UsuarioConsulta <|-- UsuarioDocente
    Usuario *-- Credencial
```

Vista resumida de servicios, patrones y MVP:

```mermaid
classDiagram
    direction LR
    class ServicioHorarios { <<interface>> }
    class Restriccion { <<abstract>> +validar()* }
    class EstrategiaDistribucion { <<abstract>> +puntuar()* }
    class Observador { <<interface>> +actualizar()* }
    class Comando { <<interface>> +ejecutar()* +deshacer()* }
    class VistaPanel { <<interface>> }
    PresentadorPanel --> VistaPanel
    PresentadorPanel --> FachadaAcadema
    PanelPrincipal ..|> VistaPanel
    FachadaAcadema --> ServicioHorarios
    ServicioHorarios <|.. ProxyGestorHorarios
    ServicioHorarios <|.. GestorHorarios
    ProxyGestorHorarios --> GestorHorarios
    Notificador <|-- GestorHorarios
    Notificador o-- Observador
    Observador <|.. Bitacora
    Observador <|.. CentroNotificaciones
    GestorHorarios --> GeneradorHorarios
    GestorHorarios --> ValidadorHorarios
    GestorHorarios --> RepositorioHorarios
    GestorHorarios *-- HistorialComandos
    HistorialComandos o-- Comando
    Comando <|.. ComandoModificarSesion
    GeneradorHorarios --> EstrategiaDistribucion
    GeneradorHorarios --> Restriccion
    Restriccion <|-- ConjuntoRestricciones
    ConjuntoRestricciones o-- Restriccion
    RepositorioHorarios <|.. RepositorioHorariosMemoria
    RepositorioHorariosMemoria <|-- RepositorioHorariosSQLite
```

## 4. Fundamentos de POO

### 4.1 Abstracción y modelado

Cada concepto del enunciado es una clase con solo los datos y operaciones que el sistema necesita:
`Facultad`, `Carrera`, `Materia`, `CursoParalelo`, `Docente`, `Aula`, `Laboratorio`, `JornadaAcademica`,
`FranjaHoraria`, `Disponibilidad`, `Tutoria`, `ActividadInstitucional`, `SesionClase`, `Horario`,
`Conflicto` y los usuarios. Lo común se abstrae en tres clases base (`modelos/base.py`):

- **`Entidad`**: todo lo que tiene id y nombre. Valida que no estén vacíos, hace el id de solo lectura, define
  igualdad por tipo e id y obliga a cada hija a implementar `describir()`.
- **`Consultable`**: todo lo que se puede usar para consultar un horario (docente, aula, materia, paralelo,
  carrera). Cada hija dice cuándo `participa_en(sesion)` y hereda `consultar_horario(horario)`.
- **`Prototipo`**: objetos que se pueden copiar (`Horario`, `SesionClase`).

### 4.2 Clases, objetos y relaciones

| Relación | Ejemplo en Academa | Cómo se ve en el código |
|---|---|---|
| Herencia | `Laboratorio` es un `Aula`; `UsuarioDocente` es un `UsuarioConsulta` | `class Laboratorio(Aula)` |
| Implementación | `RepositorioHorariosMemoria` implementa `RepositorioHorarios` | clase abstracta solo con métodos abstractos |
| Composición | La carrera solo existe dentro de su facultad; las sesiones dentro del horario; la disponibilidad dentro del docente | `facultad.agregar_carrera(...)` crea la carrera |
| Agregación | El catálogo reúne docentes y aulas; `ConjuntoRestricciones` reúne restricciones | listas de objetos creados afuera |
| Asociación | Una `SesionClase` conoce su materia, docente, paralelo, aula y franja | atributos que apuntan a otros objetos |
| Dependencia | `ServicioCatalogo` usa una `FabricaEspacios` para crear espacios | se recibe o se usa sin guardarse |

Los objetos reales se crean en `datos/constructor.py` (catálogo de ejemplo) y en `main.py` (servicios).

### 4.3 Encapsulamiento

- Atributos privados con doble guion bajo (*name mangling*): `Entidad.__id`, `Usuario.__credencial`,
  `Horario.__sesiones`, `Horario.__estado`, `Docente.__materias_habilitadas`, `Disponibilidad.__bloqueadas`,
  `FachadaAcadema.__horarios`...
- El estado del horario solo cambia con métodos que respetan las reglas (`enviar_a_revision()`, `aprobar()`,
  `rechazar()`); no existe un `horario.estado = ...` desde afuera.
- Las listas internas se entregan como tuplas o `frozenset` (`carrera.materias`, `docente.actividades`,
  `disponibilidad.bloqueadas`) para que nadie las modifique sin pasar por la clase.
- La contraseña nunca se guarda: `Credencial` guarda sal y hash PBKDF2-SHA256 y compara con
  `hmac.compare_digest`.

### 4.4 Propiedades

`@property` con *setter* que valida antes de aceptar el dato:

| Clase | Propiedad | Validación |
|---|---|---|
| `Entidad` | `id` (solo lectura), `nombre` | texto no vacío |
| `Docente` | `cedula`, `email`, `carga_horaria_maxima` | 10 dígitos, formato de correo, entre 2 y 40 horas |
| `Aula` | `capacidad` | entre 1 y 300 |
| `Materia` | `nivel`, `sesiones_semanales` | nivel 1–10, sesiones 1–5 y coherentes con el tipo |
| `CursoParalelo` | `numero_estudiantes` | entre 1 y 200 |
| `Usuario` | `nombre_usuario` | 3 a 30 caracteres permitidos |
| `Restriccion` | `prioridad` | 1 (obligatoria) o 2 (deseable) |
| `GeneradorHorarios` | `estrategia` | debe ser una `EstrategiaDistribucion` |

También hay propiedades calculadas: `JornadaAcademica.franjas`, `Horario.horas_totales`,
`SesionClase.requiere_laboratorio`, `Usuario.rol`, `Usuario.alcance`.

### 4.5 Constructores

- Cada clase hija llama al constructor del padre con `super().__init__(...)` (por ejemplo `Laboratorio`,
  `Tutoria`, `DirectorCarrera`, los repositorios SQLite).
- Python no permite varios `__init__`, así que la "sobrecarga de constructores" se hace con
  **constructores alternativos** `@classmethod`:
  - `Credencial.crear(contrasena)` y `Credencial.desde_hex(sal, hash)`.
  - `Horario.reconstruir(...)` para volver a armar un horario leído de la base de datos.
  - `Restriccion.desde_configuracion(datos, catalogo)` y `_crear(...)`, que cada regla redefine.
  - `EstadoHorario.desde_clave(clave)` (método estático) crea el estado correcto a partir de su clave.

### 4.6 Métodos

- **De instancia**: la mayoría (`docente.puede_dictar(materia)`, `horario.agregar_sesion(sesion)`).
- **De clase** (`@classmethod`): los constructores alternativos.
- **Estáticos** (`@staticmethod`): `Entidad._validar_texto`, `Credencial._calcular`, `ServicioCatalogo._nuevo_id`.
- **Abstractos** (`@abstractmethod`): `describir`, `participa_en`, `validar`, `puntuar`, `actualizar`,
  `ejecutar`/`deshacer` y todos los métodos de los contratos de vista y de repositorio.

### 4.7 Sobrecarga

- **Sobrecarga de métodos** con `functools.singledispatchmethod`: `Horario.sesiones_de(criterio)` responde
  distinto según el tipo del argumento: un `Consultable` (docente, aula, materia, paralelo o carrera), un
  `Dia` o una `FranjaHoraria`. Con otro tipo lanza `TypeError`.
- **Sobrecarga de operadores**: `__eq__` y `__hash__` en `Entidad` y `EstadoHorario`; `__lt__` con
  `@total_ordering` en `FranjaHoraria` (las franjas se ordenan con `sorted`); `__iter__`, `__len__` y
  `__contains__` en `Horario` (es una `Collection` de Python); `__iter__` y `__len__` en `Facultad` y
  `ConjuntoRestricciones`; `__contains__` en `Carrera`; `__len__` en `Disponibilidad`; `__getitem__` e
  `__iter__` en `RegistroCreadores`.
- **Parámetros opcionales** para variantes de un mismo método: `generar_propuesta(carrera, sesiones_ocupadas=(),
  semilla=None, estrategia=None, version=1)`.

## 5. Herencia, polimorfismo, clases abstractas e interfaces

### 5.1 Jerarquías

| Padre (abstracto) | Hijas | Qué redefine cada hija |
|---|---|---|
| `Usuario` | `Administrador`, `DirectorCarrera`, `UsuarioConsulta` → `UsuarioDocente` | `rol`, `alcance`, `puede_generar/ver/aprobar/modificar`, `interesado_en` |
| `Aula` | `Laboratorio` | `tipo`, `es_laboratorio`, `cumple_requisitos` |
| `ActividadDocente` | `Tutoria`, `ActividadInstitucional` | `tipo`, `verificar_compatibilidad` (la tutoría también ocupa al paralelo) |
| `EstadoHorario` | `EstadoBorrador`, `EstadoPendiente`, `EstadoAprobado`, `EstadoRechazado` | transiciones y `describir` |
| `Restriccion` | 7 reglas y `ConjuntoRestricciones` | `validar` |
| `EstrategiaDistribucion` | `DistribucionEquilibrada`, `DistribucionCompacta`, `DistribucionMatutina` | `puntuar` |
| `FabricaEspacios` | `FabricaInformatica`, `FabricaMedicina`, `FabricaQuimica`, `FabricaGenerica` | especialidades y equipamiento |
| `CreadorUsuarios` | un creador por rol | `crear_usuario` |
| `Exportador` | `ExportadorCSV`, `ExportadorHTML` | `_inicio`, `_fila`, `_fin` |
| `PresentadorCrud` | 9 presentadores de gestión | `elementos`, `fila`, `campos`, `crear`, `actualizar`, `borrar` |
| `RepositorioXMemoria` | `RepositorioXSQLite` (seis repositorios) | `guardar` y `cargar` con `super()` |

### 5.2 Clases abstractas e interfaces

Todas usan `abc.ABC` y `@abstractmethod`, así que no se pueden instanciar y obligan a las hijas a
implementar sus métodos (lo verifica `test_clases_abstractas_no_se_pueden_instanciar`).

- **Clases abstractas** (tienen código común y métodos abstractos): `Entidad`, `Usuario`, `ActividadDocente`,
  `EstadoHorario`, `Restriccion`, `FabricaEspacios`, `CreadorUsuarios`, `Exportador`, `PresentadorCrud`.
- **Interfaces** (solo métodos abstractos, son contratos): `Consultable`, `Prototipo`, `RepositorioCatalogo`,
  `RepositorioHorarios`, `PapeleraHorarios`, `RepositorioUsuarios`, `RepositorioRestricciones`,
  `RepositorioEventos`, `RepositorioNotificaciones`, `ServicioHorarios`, `Observador`, `Comando`,
  `FuenteTabular`, `EstrategiaDistribucion`, `ConstructorAcademico` y los contratos MVP `VistaLogin`,
  `VistaPanel`, `VistaCrud`, `VistaDisponibilidad` y `Navegador`.

### 5.3 Herencia múltiple

- `Docente(Entidad, Consultable)`, y lo mismo `Aula`, `Materia`, `CursoParalelo` y `Carrera`.
- `Horario(Collection, Prototipo)`: es una colección de Python y además se puede clonar.
- `GestorHorarios(ServicioHorarios, Notificador)`: implementa el servicio y además avisa a observadores.
- `PanelPrincipal(ttk.Frame, VistaPanel)`: es un widget de Tkinter y cumple el contrato de la vista.

### 5.4 Polimorfismo

El código pregunta **qué puede hacer** un objeto, nunca **de qué clase es**:

```python
# presentadores/panel.py: no hay ningún "if rol == ..."
if horario is not None and usuario.puede_aprobar(horario):
    principales += [Accion("rechazar", "Rechazar", "peligro"), Accion("aprobar", "Aprobar horario", "exito")]

# servicios/observadores.py: cada usuario decide si le interesa el evento
for usuario in self.__usuarios.listar():
    if usuario.interesado_en(evento): ...

# reglas/restricciones.py: el generador no sabe qué regla está usando
if b.obligatorias.validar(candidata, b.contexto): continue
```

Otros ejemplos: `aula.cumple_requisitos()` (aula y laboratorio responden distinto), `estado.editar()` (cada
estado decide la transición), `exportador.exportar()` y `entidad.consultar_horario()`, que el servicio de
catálogo usa para saber si un docente, aula, materia o paralelo está en un horario antes de eliminarlo.

### 5.5 Uso de `super()`

`Tutoria.verificar_compatibilidad` llama a `super()` y agrega la condición del paralelo;
`DirectorCarrera.puede_consultar` y `UsuarioConsulta.puede_consultar` amplían la regla del padre; los
repositorios SQLite llaman a `super().guardar()` antes de escribir en la base de datos.

## 6. Principios SOLID

| Principio | Dónde se aplica |
|---|---|
| **S** Responsabilidad única | `GeneradorHorarios` genera, `ValidadorHorarios` detecta conflictos, `ServicioAutenticacion` maneja la sesión, cada repositorio guarda un tipo de dato, el presentador decide y la vista dibuja. `Disponibilidad` es un componente aparte que reutilizan docentes y aulas. |
| **O** Abierto / cerrado | Las reglas de tutorías y franjas bloqueadas se agregaron como nuevas hijas de `Restriccion` sin tocar el generador. Igual con estrategias, exportadores, creadores de usuarios, fábricas de espacios y pestañas de gestión. |
| **L** Sustitución de Liskov | Cada repositorio SQLite hereda del de memoria y llama a `super()`; la aplicación usa SQLite y las pruebas memoria. La vista falsa reemplaza a la de Tkinter. `UsuarioDocente` se usa donde se espera un `UsuarioConsulta`. |
| **I** Segregación de interfaces | `RepositorioHorarios` tiene 3 métodos; borrar está aparte en `PapeleraHorarios`. Un repositorio pequeño por tipo de dato. Contratos de vista separados por pantalla. |
| **D** Inversión de dependencias | Los servicios reciben interfaces (`RepositorioHorarios`, `Restriccion`, `EstrategiaDistribucion`, `ServicioHorarios`) y todo se arma en `main.py`. Los presentadores dependen de los contratos de vista, no de Tkinter. |

La guía detallada con contraejemplos está en [SOLID.md](SOLID.md).

## 7. Patrones de diseño

Se aplican **13 patrones**: 4 creacionales, 4 estructurales y 5 de comportamiento.

| Tipo | Patrón | Clases | Archivo | Qué resuelve |
|---|---|---|---|---|
| Creacional | **Factory Method** | `CreadorUsuarios` y `CreadorAdministrador`, `CreadorDirector`, `CreadorDocente`, `CreadorConsulta`; `RegistroCreadores` | `servicios/usuarios.py` | Cada creador decide qué tipo de usuario construir (y qué dato extra necesita: facultad o docente). Agregar un rol es agregar un creador. |
| Creacional | **Abstract Factory** | `FabricaEspacios` y una fábrica por facultad | `modelos/fabricas_espacios.py` | Cada facultad crea su familia de espacios (aulas con sus características y laboratorios con su especialidad y equipamiento). |
| Creacional | **Builder** | `ConstructorAcademico`, `ConstructorCatalogo`, `DirectorUniversidad` | `datos/constructor.py` | El catálogo de ejemplo se arma paso a paso; el director define el orden de los pasos. |
| Creacional | **Prototype** | `Prototipo`, `Horario.clonar()`, `SesionClase.clonar()` | `modelos/horario.py` | "Crear nueva versión" copia el horario aprobado; el editor prueba cambios sobre una copia de la sesión. |
| Estructural | **Facade** | `FachadaAcadema` | `servicios/fachada.py` | Los presentadores usan una sola clase en lugar de diez servicios. |
| Estructural | **Proxy** (de protección) | `ProxyGestorHorarios` | `servicios/gestor_horarios.py` | Revisa los permisos del usuario antes de delegar al gestor real. |
| Estructural | **Adapter** | `AdaptadorHorario` → `FuenteTabular` | `servicios/exportacion.py` | Los exportadores esperan filas y columnas; el adaptador convierte el horario a ese formato. |
| Estructural | **Composite** | `ConjuntoRestricciones` | `reglas/restricciones.py` | Un grupo de reglas se valida igual que una sola regla (reglas académicas + restricciones de carrera). |
| Comportamiento | **State** | `EstadoHorario` y sus 4 estados | `modelos/estados.py` | Cada estado decide si el horario se puede editar, enviar, aprobar o rechazar. |
| Comportamiento | **Observer** | `Notificador`, `Observador`, `Bitacora`, `CentroNotificaciones` | `servicios/eventos.py`, `servicios/observadores.py` | Cada acción sobre un horario queda en la bitácora y notifica a los usuarios interesados sin que el gestor los conozca. |
| Comportamiento | **Strategy** | `EstrategiaDistribucion` y 3 estrategias | `reglas/estrategias.py` | El usuario elige cómo repartir las clases (equilibrada, compacta o en las mañanas) sin cambiar el generador. |
| Comportamiento | **Template Method** | `Exportador.exportar()`; `PresentadorCrud` | `servicios/exportacion.py`, `presentadores/gestion.py` | El algoritmo general es fijo y cada hija completa sus pasos (formato del archivo; datos de cada pestaña). |
| Comportamiento | **Command** | `Comando`, `ComandoModificarSesion`, `HistorialComandos` | `servicios/comandos.py` | Cada modificación manual es un objeto que se puede deshacer. |

**Singleton no se usa a propósito:** obliga a acceder a una instancia global y choca con la inyección de
dependencias (las pruebas no podrían reemplazarla). En su lugar, `main.py` crea **una sola instancia** de
cada servicio y la pasa a quien la necesita.

Ejemplo de **State**: el horario no pregunta en qué estado está; le pide al estado la transición.

```python
class EstadoPendiente(EstadoHorario):
    permite_edicion = True
    permite_revision = True

    def aprobar(self, horario):
        return EstadoAprobado()

    def rechazar(self, horario):
        return EstadoRechazado()

# Horario
def aprobar(self, revisor, observacion=""):
    self.__estado = self.__estado.aprobar(self)      # un borrador lanza TransicionInvalida
```

Ejemplo de **Proxy** y **Facade** juntos: la fachada ofrece una operación simple y el proxy protege el
acceso.

```python
class ProxyGestorHorarios(ServicioHorarios):
    def aprobar(self, usuario, horario, observacion=""):
        self._exigir(usuario.puede_aprobar(horario),
                     f"{usuario.nombre} no puede aprobar el horario de {horario.carrera.nombre}")
        self.__servicio.aprobar(usuario, horario, observacion)
```

## 8. Inyección de dependencias

`main.py` es la raíz de composición: elige los repositorios (SQLite para la aplicación, memoria para las
pruebas), crea las reglas, el generador, el validador, el gestor, los observadores y la fachada, y los conecta.

| Tipo | Ejemplo |
|---|---|
| Por constructor | `GestorHorarios(catalogo, generador, validador, repositorio)`, `ServicioCatalogo(..., fabrica_espacios=obtener_fabrica)`, `PresentadorPanel(vista, fachada, navegador)` |
| Por propiedad | `generador.estrategia = DistribucionCompacta()` (el *setter* valida el tipo) |
| Por método | `generador.generar_propuesta(carrera, ..., estrategia=...)`: la estrategia elegida en el diálogo se pasa en cada llamada |

```python
def construir_aplicacion(repos: Repositorios) -> FachadaAcadema:
    ...
    gestor = GestorHorarios(catalogo, GeneradorHorarios(catalogo, reglas, DistribucionEquilibrada()), validador,
                            horarios)
    gestor.suscribir(bitacora)
    gestor.suscribir(notificaciones)
    ...
    return FachadaAcadema(catalogo, ServicioAutenticacion(usuarios), ProxyGestorHorarios(gestor), ...)
```

## 9. Funcionamiento del sistema

### 9.1 Roles y permisos

| Acción | Administrador | Director (su facultad) | Docente (su facultad) | Estudiante |
|---|---|---|---|---|
| Gestionar catálogo y usuarios | ✓ | | | |
| Generar, regenerar, descartar | ✓ | | | |
| Modificar a mano | En edición o rechazado | Mientras está pendiente | | |
| Enviar a aprobación, nueva versión | ✓ | | | |
| Aprobar o rechazar | | ✓ con contraseña | | |
| Ver horarios | Todos | Todos menos los que están en edición | Aprobados | Aprobados |
| Exportar | Aprobados | Aprobados | Aprobados | Aprobados |
| Recibe notificación de | Aprobado / rechazado | Enviado a aprobación | Aprobado | — |

Los permisos son métodos polimórficos de cada clase de usuario; el `ProxyGestorHorarios` los hace cumplir y
el presentador los usa para mostrar u ocultar botones.

### 9.2 Estados del horario

```mermaid
stateDiagram-v2
    [*] --> Borrador: generar
    Borrador --> Borrador: modificar
    Borrador --> Pendiente: enviar (sin conflictos)
    Pendiente --> Pendiente: el director modifica
    Pendiente --> Aprobado: aprobar (sin conflictos)
    Pendiente --> Rechazado: rechazar (con motivo)
    Rechazado --> Borrador: modificar
    Rechazado --> Pendiente: enviar
    Aprobado --> Borrador: crear nueva versión (copia)
```

Regenerar o descartar es posible en cualquier estado; regenerar crea una nueva versión en edición.

### 9.3 Generador automático

`GeneradorHorarios.generar_propuesta()` (`servicios/generador.py`):

1. **Requerimientos:** por cada paralelo y cada materia de su nivel, una sesión por cada sesión semanal. La
   materia teórico-práctica tiene una sesión en laboratorio. Se ordenan de la más difícil (laboratorio,
   pocos docentes habilitados) a la más fácil.
2. **Verificación de recursos:** si una materia no tiene docente habilitado o no hay espacio con capacidad,
   se informa antes de buscar.
3. **Búsqueda con retroceso (*backtracking*):** para cada requerimiento se prueban candidatas (franja,
   docente, espacio). Una candidata se acepta solo si cumple **todas las reglas obligatorias** (incluidas
   las sesiones ya aprobadas de otras carreras). Si un requerimiento no tiene salida, se deshace la
   decisión anterior y se prueba la siguiente.
4. **Mismo docente por materia y paralelo**, y antes de asignar un docente nuevo se comprueba que le alcance
   la carga horaria para todas las sesiones de esa materia.
5. **Preferencias:** las candidatas se ordenan primero por las reglas deseables (no repetir la materia el
   mismo día) y luego por la estrategia elegida.
6. Regenerar usa una semilla aleatoria para obtener una propuesta distinta.

Con los datos de ejemplo, cada carrera genera sus 22 sesiones sin conflictos con cualquiera de las tres
estrategias.

### 9.4 Validación y conflictos

`ValidadorHorarios.detectar_conflictos()` pasa cada sesión por todas las reglas activas y además revisa que
el plan de estudios esté completo.

| Conflicto del documento ACADEMA2 | Regla que lo detecta |
|---|---|
| Docente asignado a dos actividades simultáneas | `RestriccionCompatibilidadGrupos` |
| Aula asignada a dos grupos en el mismo período | `RestriccionCompatibilidadGrupos` |
| Grupo con dos asignaturas simultáneas | `RestriccionCompatibilidadGrupos` |
| Tutoría coincidiendo con una clase | `RestriccionActividadesDocente` (polimorfismo de `Tutoria`) |
| Docente asignado fuera de su disponibilidad | `RestriccionDisponibilidad` (también carga máxima y aula no disponible) |
| Espacio que no cumple los requisitos | `RestriccionEspacio` (capacidad, aula o laboratorio, especialidad y facultad) |
| Adicionales | `RestriccionDocenteHabilitado`, `RestriccionFranjaBloqueada`, `RestriccionDistribucionSemanal` (deseable) y plan de estudios |

Las reglas con prioridad 1 son **obligatorias** (bloquean enviar y aprobar); las de prioridad 2 son
**deseables** (solo avisos). Desde **Gestión → Restricciones** se activan, se cambia su prioridad y se crean
bloqueos de franjas por carrera.

### 9.5 Edición manual, deshacer y versiones

- Doble clic en una clase abre el editor con las franjas, espacios y docentes válidos. Cada cambio se
  **evalúa antes de guardar** sobre una copia de la sesión (Prototype).
- Guardar crea un `ComandoModificarSesion` (Command) que queda en el historial de la carrera; **Deshacer
  cambio** lo revierte.
- Si se modifica un horario rechazado, vuelve a "En edición" (State).
- Cuando cambian los datos (por ejemplo, una materia nueva), el validador muestra "Plan de estudios" como
  conflicto y el administrador regenera.

### 9.6 Notificaciones y bitácora

`GestorHorarios` es un `Notificador`. Cada acción (generar, modificar, enviar, aprobar, rechazar, nueva
versión, descartar) crea un `Evento`; la `Bitacora` lo guarda y el `CentroNotificaciones` lo entrega a los
usuarios que dicen estar interesados (`usuario.interesado_en(evento)`).

### 9.7 Gestión académica

La ventana **Gestión académica** tiene diez pestañas. Nueve son tablas con agregar, editar y eliminar
(Template Method en `PresentadorCrud`) y una es la grilla de disponibilidad. El servicio de catálogo impide
borrar datos usados por un horario (un docente asignado, una jornada con clases, una carrera con horario) y
crea los espacios con la fábrica de la facultad.

### 9.8 Exportación

Solo los horarios aprobados se exportan. `ExportadorCSV` usa `;` y UTF-8 con BOM para que Excel lo abra
bien; `ExportadorHTML` genera una página imprimible.

## 10. Base de datos

El sistema guarda todo en **SQLite** (`datos/academa.db`), con 16 tablas: facultades, carreras, materias,
paralelos, jornadas, espacios, docentes, docente_materias, no_disponibilidad, actividades, restricciones,
usuarios, horarios, sesiones, bitácora y notificaciones.

- `BaseDatosSQLite` es un **gestor de contexto**: todo lo que se hace dentro de `with bd as cursor:` es una
  sola transacción (se confirma al salir o se revierte si hay un error).
- Cada repositorio SQLite hereda del de memoria (Liskov), así que la lógica de búsqueda es la misma y solo
  se agrega la escritura en la base de datos.
- Las consultas usan parámetros (`?`), nunca texto concatenado con datos del usuario.

**Sobre PostgreSQL:** no estaba instalado en el equipo de desarrollo, y SQLite viene con Python, así que
cualquiera puede ejecutar el proyecto con `python main.py` sin instalar ni configurar un servidor. Gracias
a la inversión de dependencias, usar PostgreSQL solo requiere escribir repositorios que implementen las
mismas interfaces (por ejemplo `RepositorioHorariosPostgreSQL`) y cambiar la función que los crea en
`main.py`; ninguna otra clase cambia.

## 11. Pruebas automáticas

67 pruebas con `unittest` (`python -m unittest discover -s pruebas -t .`):

| Archivo | Qué comprueba |
|---|---|
| `test_modelos.py` | Clases abstractas, id de solo lectura, *setters* que validan, contraseñas con hash, composición, franjas, transiciones de estado, herencia y `super()`, polimorfismo de `Consultable`, sobrecarga de `sesiones_de` y de operadores, Prototype y permisos de cada rol |
| `test_patrones.py` | Factory Method, Abstract Factory, Builder, Facade, Proxy, Adapter, Template Method, Composite, Observer, Strategy (las 3 estrategias en las 3 carreras sin conflictos), inyección por propiedad y Command |
| `test_servicios.py` | Generación de todas las carreras, respeto de disponibilidad, tutorías, laboratorios y bloqueos; los 6 conflictos del documento; validación antes de enviar; flujo completo por roles con notificaciones; exportación; regeneración tras cambios; reglas de gestión y de usuarios |
| `test_sqlite.py` | Guardar en SQLite, volver a abrir y recuperar horario, estado, disponibilidad, actividades, restricciones, notificaciones, bitácora y usuarios |
| `test_presentadores.py` | Presentadores con vistas falsas: login, botones por rol y estado, aprobación con contraseña, vista inicial del docente, editor de sesiones, CRUD, disponibilidad; y que las vistas no importen el modelo |

## 12. Cumplimiento de la rúbrica

| Criterio | Dónde se demuestra |
|---|---|
| **1. Fundamentos de POO:** abstracción y diagrama; clases, objetos y relaciones; encapsulamiento, propiedades, constructores, métodos y sobrecarga | Secciones 3 y 4; `modelos/`; diagrama en `docs/` |
| **2. Herencia y polimorfismo con clases abstractas e interfaces** | Sección 5; jerarquías de `Usuario`, `Aula`, `ActividadDocente`, `EstadoHorario`, `Restriccion`; interfaces de repositorio, servicio y vista |
| **3. SOLID y patrones (al menos uno de cada tipo)** | Secciones 6 a 8: 13 patrones (4 creacionales, 4 estructurales, 5 de comportamiento), los 5 principios y los 3 tipos de inyección |
| **4. Sistema funcional según ACADEMA2** | Sección 9, tabla de funcionalidades del README y las 67 pruebas |

## 13. Limitaciones y mejoras posibles

- Un horario por carrera y periodo; no se manejan varios periodos académicos a la vez.
- Las notificaciones son internas (no se envían correos).
- Para muchas carreras grandes, el *backtracking* podría tardar; se podría combinar con heurísticas más
  avanzadas o con un solucionador de restricciones.
- La base de datos es local; para varios usuarios a la vez convendría PostgreSQL con los repositorios
  correspondientes, como se explica en la sección 10.

## Matriz de verificación para la defensa

Esta matriz permite registrar lo observado durante un ensayo de Academa. Use una
carrera con datos de ejemplo y anote la revisión del repositorio que está demostrando.

```powershell
git log -1 --oneline
python -m unittest discover -s pruebas -t . -v
```

### Generación, edición y conflictos

| Caso | Condición inicial | Acción | Resultado esperado |
| --- | --- | --- | --- |
| GE-01 | Carrera sin propuesta | Generar y seleccionar Equilibrada | Aparece un horario editable |
| GE-02 | Horario generado | Consultar los paralelos por separado | Cada vista muestra las sesiones que le corresponden |
| GE-03 | Dos grupos con clases en franjas distintas | Proponer la misma aula en la misma franja | Verificación informa doble ocupación |
| GE-04 | Un docente dicta dos clases | Mover una a la franja de la otra | Verificación informa simultaneidad |
| GE-05 | Propuesta con un conflicto obligatorio guardado | Intentar enviar a aprobación | El sistema impide enviar hasta corregirlo |
| GE-06 | Cambio guardado y reversible | Pulsar Deshacer cambio | La sesión recupera sus datos previos |

### Aprobación, consulta y persistencia

| Caso | Condición inicial | Acción | Resultado esperado |
| --- | --- | --- | --- |
| AP-01 | Propuesta válida en edición | Enviar como administrador | La propuesta queda pendiente |
| AP-02 | Propuesta pendiente de Ingeniería en Software | Revisar como director de la facultad | Se muestran las acciones de revisión |
| AP-03 | Propuesta pendiente | Consultar con el perfil de consulta | La propuesta pendiente permanece fuera de la vista |
| AP-04 | Propuesta pendiente | Aprobar y confirmar como director | La propuesta cambia al estado aprobado |
| AP-05 | Horario aprobado | Consultar y exportar a HTML | El archivo se puede abrir y contiene el horario |
| AP-06 | Horario aprobado registrado | Cerrar la aplicación y abrirla de nuevo | Se recupera la aprobación y la sesión seleccionada |

### Qué anotar en cada ensayo

- Identificador del caso y revisión que se usó.
- Carrera, paralelo y usuario de prueba.
- Datos concretos de la sesión antes de la acción.
- Resultado observado e indicador o mensaje que apareció.
- Nombre de la captura o archivo exportado, si corresponde.
- Incidencia pendiente si lo observado difiere del resultado esperado.

### Ejemplo de registro durante la demostración

| Campo | Valor que se completa en vivo |
| --- | --- |
| Caso elegido | GE-03 |
| Sesión que se edita | Materia y paralelo del horario generado |
| Franja de destino | Día y hora de la sesión que ocupa el aula |
| Espacio de destino | Aula que coincide con la segunda sesión |
| Resultado observado | Texto del aviso mostrado en Verificación |
| Cierre | Cancelación de la edición o reversión del movimiento |

Para comprobar la persistencia, compare la misma sesión antes y después de reabrir.
Si el objetivo es mostrar control por roles, capture la consulta pendiente y la consulta
aprobada con la misma carrera. Registre como resultado únicamente lo observado en el ensayo.
