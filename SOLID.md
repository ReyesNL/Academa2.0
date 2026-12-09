# Principios SOLID en Academa: guía para la exposición

Todos los códigos de esta guía son **los mismos de la diapositiva del grupo**
(`Principios_SOLID_Academa.pptx`). Para cada principio está:

- **Qué dice** el principio.
- **Ejemplo**: el código "En Academa (código real)" de la diapositiva y su explicación.
- **Contraejemplo**: el código "Sin el principio" de la diapositiva y su explicación.
- **Qué decir**: lo que puedes decir en la exposición.

> **Actualizado para el proyecto final.** Los contraejemplos son los mismos de la diapositiva. Los
> ejemplos ✓ se actualizaron al código final: el repositorio JSON del avance se reemplazó por
> **SQLite** (`RepositorioHorariosSQLite`), `Restriccion` ahora tiene **siete hijas** y un grupo
> (`ConjuntoRestricciones`), y las interfaces de repositorio están en `repositorios/interfaces.py`.
> Si la diapositiva todavía dice `RepositorioHorariosJSON`, el nombre actual es `RepositorioHorariosSQLite`.

| Letra | Principio | Idea en una línea |
|---|---|---|
| **S** | Responsabilidad Única | Un servicio = una tarea |
| **O** | Abierto / Cerrado | Regla nueva = nueva hija de `Restriccion` |
| **L** | Sustitución de Liskov | El repositorio SQLite sustituye al de memoria |
| **I** | Segregación de Interfaces | `RepositorioHorarios`: solo 3 métodos; borrar va en `PapeleraHorarios` |
| **D** | Inversión de Dependencias | Todo se inyecta desde `main.py` |

---

## S · Responsabilidad Única

> **Cada clase hace una sola cosa y tiene una sola razón para cambiar.**

### ✗ Contraejemplo (sin el principio)

```python
class GestorHorarios:
  generar()
  validar()
  iniciar_sesion()
  guardar_en_json()
  dibujar_tabla()
```

**Explicación:** una sola clase hace cinco trabajos distintos: generar el horario, validarlo, manejar
el login, guardar en un archivo JSON y dibujar la tabla en pantalla. Por eso tiene **cinco razones para
cambiar**. Si se modifica la forma de guardar, se puede romper la generación; la clase crece sin control
y es difícil de probar.

> Ojo: este `GestorHorarios` es un ejemplo **inventado**. El `GestorHorarios` real del proyecto no hace
> esto; solo coordina a los demás servicios.

### ✓ Ejemplo (código real de Academa)

```python
class GeneradorHorarios:
  generar_propuesta()
class ValidadorHorarios:
  detectar_conflictos()
class ServicioAutenticacion:
  iniciar_sesion()
class RepositorioHorarios:
  guardar()
```

📁 `servicios/` · `repositorios/`

**Explicación:** en Academa ese trabajo está repartido en cuatro clases, cada una con **una sola tarea**:

- `GeneradorHorarios.generar_propuesta()` arma automáticamente la propuesta de horario.
- `ValidadorHorarios.detectar_conflictos()` revisa el horario y lista los conflictos (cruces, aula
  incorrecta, docente no disponible).
- `ServicioAutenticacion.iniciar_sesion()` verifica el usuario y la contraseña.
- `RepositorioHorarios.guardar()` guarda los horarios.

Si cambia el login, solo se toca `ServicioAutenticacion`; si cambia la forma de guardar, solo el
repositorio. Cada clase tiene una sola razón para cambiar. Lo mismo pasa en la interfaz: la vista
Tkinter solo dibuja y el presentador decide qué mostrar (patrón MVP).

### 🗣️ Qué decir

*"El principio de Responsabilidad Única dice que cada clase debe hacer una sola cosa. En el
contraejemplo, una clase genera, valida, inicia sesión, guarda en JSON y dibuja la tabla: tiene cinco
razones para cambiar. En Academa lo separamos: el GeneradorHorarios genera, el ValidadorHorarios
detecta conflictos, el ServicioAutenticacion maneja el inicio de sesión y el RepositorioHorarios
guarda. Si cambia una de esas cosas, solo modificamos su clase."*

---

## O · Abierto / Cerrado

> **El código debe estar abierto a la extensión y cerrado a la modificación:** agregar una regla nueva
> no obliga a modificar el generador ni el validador.

### ✗ Contraejemplo (sin el principio)

```python
if regla == "espacio":
  ...
elif regla == "disp.":
  ...
# regla nueva = editar aquí
```

**Explicación:** todas las reglas están dentro de un mismo `if / elif`. Cada vez que se quiere agregar
una regla nueva hay que **abrir y modificar** este código, que ya funcionaba, con el riesgo de dañar
las reglas anteriores. Mientras más reglas haya, más largo y frágil se vuelve.

### ✓ Ejemplo (código real de Academa)

```python
class Restriccion(ABC):
  @abstractmethod
  def validar(self, sesion, sesiones)
# 7 hijas: Disponibilidad, Espacio,
# CompatibilidadGrupos, DocenteHabilitado,
# ActividadesDocente, DistribucionSemanal,
# FranjaBloqueada
# el generador solo llama validar()
```

📁 `reglas/restricciones.py` · `servicios/`

**Explicación:**

- `Restriccion` es una **clase abstracta** (`ABC`): no se puede crear directamente y obliga a cada
  regla a tener su propio método `validar()` (por eso el `@abstractmethod`).
- Cada regla es una **clase hija**:
  - `RestriccionDisponibilidad`: el docente y el aula están libres.
  - `RestriccionEspacio`: el aula tiene capacidad y es del tipo correcto (aula o laboratorio).
  - `RestriccionCompatibilidadGrupos`: no hay cruces de horario.
  - `RestriccionDocenteHabilitado`: el docente puede dictar esa materia.
  - `RestriccionActividadesDocente`: la clase no choca con tutorías ni actividades del docente.
  - `RestriccionDistribucionSemanal`: una materia no se repite el mismo día (deseable).
  - `RestriccionFranjaBloqueada`: la carrera no programa clases en ciertas franjas.
- El generador y el validador **solo llaman `validar()`**, sin preguntar qué regla es. Incluso un
  `ConjuntoRestricciones` (patrón Composite) se usa igual que una sola regla.

Así se agregaron las reglas de tutorías y de franjas bloqueadas en el proyecto final: se crearon **otras
clases hijas** y el generador y el validador no se modificaron. Lo mismo pasa con las estrategias de
distribución (`EstrategiaDistribucion`) y los formatos de exportación (`Exportador`).

### 🗣️ Qué decir

*"El principio Abierto/Cerrado dice que el código debe poder extenderse sin modificar lo que ya
funciona. En el contraejemplo, las reglas están en un if/elif y cada regla nueva obliga a editar ese
código. En Academa todas las reglas heredan de la clase abstracta Restriccion, que obliga a
implementar validar(). Tenemos siete hijas y el generador solo llama validar(). Para agregar las
reglas de tutorías y de franjas bloqueadas creamos otras clases hijas y no tocamos el generador."*

---

## L · Sustitución de Liskov

> **Una clase hija debe poder usarse en lugar de su clase padre sin romper nada.** Aquí: el repositorio
> SQLite puede usarse donde se espera el de memoria.

### ✗ Contraejemplo (sin el principio)

```python
class RepoJSON(RepoMemoria):
  def guardar(horario):
    self._escribir()
    # sin super(): obtener()
    # no encuentra nada
```

**Explicación:** este hijo redefine `guardar()` pero **no llama a `super()`**, es decir, no hace lo que
hacía el padre. Escribe el archivo, pero el horario nunca queda guardado en el repositorio, así que
después `obtener()` no encuentra nada: el horario "desaparece". El hijo **no puede reemplazar** al
padre, porque rompe lo que el padre prometía: *lo que se guarda, se puede obtener*.

> Detalle de la diapositiva: a `def guardar(horario):` le falta `self`; debería ser
> `def guardar(self, horario):`.

### ✓ Ejemplo (código real de Academa)

```python
class RepositorioHorariosMemoria(RepositorioHorarios, PapeleraHorarios):
  def guardar(self, horario): ...
class RepositorioHorariosSQLite(
    RepositorioHorariosMemoria):
  def guardar(self, horario):
    super().guardar(horario)
    with self.bd as cursor:
      ...   # escribe el horario y sus sesiones
```

📁 `repositorios/memoria.py` · `repositorios/sqlite.py`

**Explicación:**

- `RepositorioHorariosMemoria` guarda los horarios en memoria mientras el programa está abierto.
- `RepositorioHorariosSQLite` **hereda** de él. En `guardar()` primero llama a
  `super().guardar(horario)`, que hace exactamente lo que hacía el padre, y después escribe en la base
  de datos SQLite dentro de una transacción para que no se pierda al cerrar el programa.
- Lo mismo hacen los otros cinco repositorios SQLite (catálogo, usuarios, restricciones, bitácora y
  notificaciones).

El hijo **respeta** lo que hacía el padre y solo **agrega** algo. Por eso puede usarse en su lugar sin
problema: la aplicación usa SQLite y las pruebas usan memoria, y el resto del sistema funciona igual con
los dos. La vista falsa de las pruebas también cumple Liskov: reemplaza a la vista Tkinter sin que el
presentador lo note.

### 🗣️ Qué decir

*"El principio de Liskov dice que una clase hija debe poder reemplazar a su padre sin romper el
programa. En el contraejemplo, el RepoJSON redefine guardar() pero no llama a super(), así que el
horario nunca se guarda en el repositorio y obtener() no encuentra nada. En Academa,
RepositorioHorariosSQLite hereda de RepositorioHorariosMemoria y en guardar() primero llama a
super().guardar() y después escribe en la base de datos. Respeta al padre y solo agrega algo, por eso
el de SQLite puede usarse donde se espera el de memoria."*

---

## I · Segregación de Interfaces

> **Ninguna clase debe estar obligada a implementar métodos que no usa.** La interfaz del repositorio
> es mínima: solo lo que todos necesitan.

### ✗ Contraejemplo (sin el principio)

```python
class Repositorio(ABC):
  guardar_horario()
  guardar_usuario()
  enviar_correo()
  exportar_pdf()
# todos implementan todo
```

**Explicación:** es una interfaz "gorda", con métodos que no tienen relación entre sí: guardar
horarios, guardar usuarios, enviar correos y exportar PDF. **Todas** las clases que la implementen
estarían obligadas a escribir los cuatro métodos, aunque no los usen. Un repositorio de horarios
tendría que "saber" enviar correos, y terminaría con métodos vacíos o que lanzan errores.

### ✓ Ejemplo (código real de Academa)

```python
class RepositorioHorarios(ABC):
  @abstractmethod
  def guardar(self, horario)
  @abstractmethod
  def obtener(self, carrera_id)
  @abstractmethod
  def listar(self)
```

📁 `repositorios/interfaces.py`

**Explicación:** `RepositorioHorarios` es una **interfaz** (clase abstracta con solo métodos
abstractos). Tiene **solo 3 métodos**, que son los que cualquier repositorio de horarios necesita:

- `guardar(horario)`: guarda un horario.
- `obtener(carrera_id)`: busca el horario de una carrera.
- `listar()`: devuelve todos los horarios.

Los repositorios de memoria y SQLite implementan los tres y los usan de verdad; ninguno está obligado a
escribir métodos que no le sirven. Borrar un horario está en otra interfaz, `PapeleraHorarios`, porque
solo el gestor lo necesita al descartar. Exportar es otra interfaz aparte (`Exportador`), y cada
tipo de dato tiene su repositorio pequeño: catálogo, usuarios, restricciones, bitácora y
notificaciones. Lo mismo pasa con las vistas: `VistaLogin`, `VistaPanel`, `VistaCrud` y
`VistaDisponibilidad` son contratos separados.

### 🗣️ Qué decir

*"El principio de Segregación de Interfaces dice que una clase no debe estar obligada a implementar
métodos que no usa. En el contraejemplo, la interfaz Repositorio mezcla guardar horarios, guardar
usuarios, enviar correos y exportar PDF, y todos tendrían que implementar todo. En Academa la interfaz
RepositorioHorarios tiene solo tres métodos: guardar, obtener y listar, que son justo los que todos
los repositorios necesitan."*

---

## D · Inversión de Dependencias

> **Las clases no deben crear sus dependencias ni atarse a clases concretas: deben recibirlas desde
> afuera.** El gestor recibe sus dependencias; no las crea él mismo.

### ✗ Contraejemplo (sin el principio)

```python
class GestorHorarios:
  def __init__(self):
    self.repo = RepoJSON()
    self.gen = Generador()
# atado a JSON
```

**Explicación:** el gestor **crea él mismo** su repositorio y su generador dentro del `__init__`, así
que queda **atado a JSON**. Para guardar en una base de datos habría que modificar el gestor, y las
pruebas no podrían usar otro repositorio: escribirían en el archivo real de la aplicación.

### ✓ Ejemplo (código real de Academa)

```python
gestor = GestorHorarios(
  catalogo,
  GeneradorHorarios(catalogo,
                    restricciones),
  ValidadorHorarios(restricciones),
  repositorio)
# pruebas: repositorio en memoria
```

📁 `main.py`

**Explicación:**

- En `main.py` se crean los objetos y se le **pasan** al `GestorHorarios` por el constructor: el
  catálogo, el generador (con sus restricciones), el validador y el repositorio. A esto se le llama
  **inyección de dependencias**.
- El gestor no sabe si el repositorio es SQLite o de memoria; solo lo usa.
- Por eso la aplicación le pasa el repositorio SQLite y **las pruebas le pasan uno en memoria**, sin
  cambiar ni una línea del gestor. Así se pasó de JSON a SQLite: solo cambió `main.py`. Si mañana se
  usa PostgreSQL, se crea otro repositorio y se cambia `main.py`.
- Se usan los tres tipos de inyección: por **constructor** (el gestor), por **propiedad**
  (`generador.estrategia = ...`) y por **método** (`generar_propuesta(..., estrategia)`).
- Los presentadores dependen de los contratos de vista (`VistaPanel`), no de Tkinter.

### 🗣️ Qué decir

*"El principio de Inversión de Dependencias dice que una clase no debe crear sus dependencias, sino
recibirlas desde afuera. En el contraejemplo, el GestorHorarios crea su RepoJSON y su Generador dentro
del init, y queda atado a JSON. En Academa, en main.py le pasamos al gestor el catálogo, el generador,
el validador y el repositorio por el constructor. Así, en las pruebas le inyectamos un repositorio en
memoria sin modificar el gestor."*

---

## Resumen para repasar

| Principio | Contraejemplo (✗) | Ejemplo en Academa (✓) |
|---|---|---|
| **S** Responsabilidad Única | Una clase con `generar`, `validar`, `iniciar_sesion`, `guardar_en_json` y `dibujar_tabla` | `GeneradorHorarios`, `ValidadorHorarios`, `ServicioAutenticacion` y `RepositorioHorarios`: una tarea cada uno |
| **O** Abierto / Cerrado | `if regla == "espacio": ... elif ...` | `Restriccion` abstracta con 7 hijas; el generador solo llama `validar()` |
| **L** Sustitución de Liskov | `RepoJSON` sin `super()`: `obtener()` no encuentra nada | `RepositorioHorariosSQLite` llama `super().guardar()` y luego escribe en SQLite |
| **I** Segregación de Interfaces | `Repositorio` con `guardar_usuario`, `enviar_correo`, `exportar_pdf`... | `RepositorioHorarios` con solo `guardar`, `obtener` y `listar`; `PapeleraHorarios` aparte |
| **D** Inversión de Dependencias | `GestorHorarios` crea `RepoJSON()` y `Generador()` en su `__init__` | `main.py` le pasa todo al `GestorHorarios` por el constructor |

**Truco para memorizar el orden:** **S**olo **O**rganiza **L**as **I**deas **D**ivididas.

## Comprobar la sustitución de repositorios

```powershell
python -m unittest pruebas.test_sqlite -v
```

Las pruebas de servicios suelen trabajar con repositorios en memoria. Esta suite
crea una base SQLite temporal y construye la aplicación con los repositorios
persistentes. El caso de reapertura verifica que el horario conserva su aprobación
y que se recuperan las sesiones y los datos asociados. Ambas configuraciones
construyen la aplicación mediante la misma función de composición.

## Evidencias para explicar SOLID

Durante la defensa, elija un punto de entrada y siga sus dependencias. La generación,
la edición y la exportación son ejemplos porque cada recorrido pasa por varias clases
con responsabilidades observables.

### Responsabilidad única en una edición

La tabla presenta el horario y recibe interacciones. El presentador prepara los datos
para el diálogo. El servicio coordina la modificación y el validador aplica las reglas
académicas. Si cambia el texto o el color de una alerta, busque en la vista. Si cambia
qué constituye un conflicto, busque en las reglas.

### Abierto y cerrado en la distribución

Las estrategias de distribución se encuentran en `reglas/estrategias.py`. Revise
cómo el generador utiliza la estrategia seleccionada para ordenar la búsqueda. Las
reglas obligatorias siguen aplicándose cuando cambia la preferencia de distribución.

Un ejercicio para la exposición es generar con dos estrategias usando los mismos
datos de prueba. Compare el resultado con el criterio de cada estrategia y valide
ambas propuestas antes de atribuir la diferencia a la distribución.

### Sustitución e inversión de dependencias en persistencia

En `main.py`, siga `repositorios_memoria` y `repositorios_sqlite` hasta
`construir_aplicacion`. Identifique qué dependencias recibe esta función y qué
servicios se construyen después. La raíz de composición conoce las implementaciones
concretas y el gestor trabaja con el contrato de repositorio que recibe.

La prueba con SQLite abre dos veces la misma base temporal. Después de la reapertura
compara las sesiones recuperadas y el estado de aprobación. La configuración en memoria
sirve para comprobar reglas en ejecuciones aisladas sin preparar un archivo de datos.

### Segregación de interfaces en el repositorio

Revise `repositorios/interfaces.py` y ubique los contratos de catálogo, horarios,
usuarios y notificaciones. Para explicar su separación, elija dos acciones de la
aplicación e indique qué información necesita cada una. Consultar el horario de una
carrera pide una operación diferente de marcar notificaciones como leídas.

### Preguntas para comprobar la explicación

| Pregunta | Dónde buscar |
| --- | --- |
| ¿Qué función selecciona las implementaciones de persistencia? | `main.py` |
| ¿Qué clase recibe el repositorio de horarios? | `servicios/gestor_horarios.py` |
| ¿Dónde se separan los contratos de acceso a datos? | `repositorios/interfaces.py` |
| ¿Qué casos se pueden ejecutar sin abrir ventanas? | `pruebas/test_presentadores.py` |
| ¿Qué verifica una segunda conexión a la misma base temporal? | `pruebas/test_sqlite.py` |

### Comandos de apoyo

```powershell
python -m unittest pruebas.test_presentadores -v
python -m unittest pruebas.test_sqlite -v
```

Al mostrar cada suite, relacione los resultados con el comportamiento comprobado.
La primera cubre interacciones mediante vistas de prueba. La segunda incluye el
almacenamiento y la recuperación de información desde SQLite.
