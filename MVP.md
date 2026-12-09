# Guía de estudio: MVC, MVP y MVVM en Academa

Idea central para recordar: **escogimos MVP porque saca la lógica de la pantalla a una clase que se puede probar sin abrir ventanas, y porque funciona bien con Tkinter.**

---

## 1. ¿Qué son estos patrones?

Son **patrones de arquitectura para la interfaz de usuario**. Los tres buscan lo mismo: **separar los datos y la lógica del sistema (modelo) de lo que se ve en pantalla (vista)**. Se diferencian en **quién conecta** el modelo con la vista y **cómo**.

| Patrón | Partes | Quién conecta el modelo con la vista |
|---|---|---|
| **MVC** | Modelo, Vista, Controlador | El **controlador** recibe las acciones del usuario y actualiza el modelo. La vista **lee el modelo directamente**. |
| **MVP** | Modelo, Vista, Presentador | El **presentador** hace todo: recibe las acciones de la vista, consulta el modelo y le dice a la vista qué mostrar. La vista **nunca toca el modelo**. |
| **MVVM** | Modelo, Vista, ViewModel | El **ViewModel** guarda el estado de la pantalla y la vista se **enlaza automáticamente** a él (*data binding*): cuando el ViewModel cambia, la vista se actualiza sola. |

### Cómo se comunican

```
MVC:   Usuario → Controlador → Modelo
                                  ↓
                     Vista lee el Modelo y se dibuja

MVP:   Usuario → Vista → Presentador → Modelo
                   ↑          │
                   └──────────┘  el Presentador le dice a la Vista qué mostrar
                                 (la Vista no conoce al Modelo)

MVVM:  Usuario → Vista ⇄ ViewModel → Modelo
                  (enlace automático de datos)
```

### Las partes en palabras simples

- **Modelo:** los datos y las reglas del negocio. En Academa: `Horario`, `Materia`, `Docente`, las restricciones, el generador y el `GestorHorarios`.
- **Vista:** lo que el usuario ve y toca: ventanas, botones, tablas. En Academa: lo que está en `vistas/` (Tkinter).
- **Controlador (MVC):** recibe los clics y llama al modelo.
- **Presentador (MVP):** intermediario entre la vista y el modelo; decide **qué** se muestra y **cuándo**.
- **ViewModel (MVVM):** una "versión para pantalla" del modelo, con propiedades a las que la vista se enlaza.

---

## 2. Cómo quedó Academa con MVP

```
vistas/ (Tkinter)            presentadores/ (sin Tkinter)          servicios/ + modelos/
┌──────────────────┐  evento  ┌────────────────────┐  usa   ┌───────────────────────┐
│ PanelPrincipal   │ ───────► │ PresentadorPanel   │ ─────► │ FachadaAcadema        │
│ (VistaPanel)     │ ◄─────── │                    │ ◄───── │  → Proxy → Gestor ... │
└──────────────────┘ mostrar_ └────────────────────┘ datos  └───────────────────────┘
        ▲            tabla()          ▲
        │ implementa                  │ depende de
        └──────── presentadores/contratos.py (VistaPanel, VistaCrud, Navegador...) ┘
```

| Capa | Carpeta | Qué hace | ¿Usa Tkinter? |
|---|---|---|---|
| **Modelo** | `modelos/`, `reglas/`, `servicios/`, `repositorios/` | Datos, reglas, generación, validación, permisos y base de datos | No |
| **Presentador** | `presentadores/` | Decide qué botones ve cada rol, qué texto va en cada celda, qué vistas ofrece "Ver horario de:", qué mensaje mostrar | No |
| **Vista** | `vistas/` | Dibuja lo que el presentador le manda y le avisa los clics | Sí |

- **Contratos (`presentadores/contratos.py`):** `VistaLogin`, `VistaPanel`, `VistaCrud`, `VistaDisponibilidad` y `Navegador` son clases abstractas. El presentador solo conoce estas interfaces.
- **Modelos de vista (`presentadores/modelos_vista.py`):** el presentador no le pasa objetos `Horario` a la vista, sino datos ya listos para dibujar (`DatosTabla`, `CeldaSesion`, `Accion`, `Campo`...).
- **Presentadores:** `PresentadorLogin`, `PresentadorPanel`, `PresentadorDisponibilidad` y la familia `PresentadorCrud` (Carreras, Materias, Paralelos, Docentes, Espacios, Jornadas, Actividades, Restricciones, Usuarios), que usa el patrón **Template Method**.
- **`FabricaPresentadores`:** las vistas le piden su presentador; así ninguna vista conoce la fachada ni los servicios.
- **Vistas Tkinter:** `VentanaPrincipal` (implementa `Navegador`), `PantallaLogin`, `PanelPrincipal`, `VentanaGestion` con sus pestañas y los diálogos.

Ejemplo real: el presentador decide los botones según lo que cada usuario **puede** hacer (polimorfismo), y la vista solo los dibuja.

```python
# presentadores/panel.py
def _calcular_acciones(self, horario):
    usuario = self.usuario
    principales, extras = [], []
    if usuario.puede_generar():
        if horario is None:
            principales.append(Accion("generar", "Generar horario", "primario"))
        ...
    if horario is not None and usuario.puede_aprobar(horario):
        principales += [Accion("rechazar", "Rechazar", "peligro"), Accion("aprobar", "Aprobar horario", "exito")]
    ...

# vistas/panel.py
def mostrar_acciones(self, acciones, extras):
    self._botones(self.acciones, acciones)
    self._botones(self.extras, extras)
```

## 3. Cómo se prueba

En `pruebas/test_presentadores.py` cada presentador recibe una **vista falsa** que implementa el mismo contrato y solo guarda lo que recibe:

```python
vista = vista_falsa(VistaPanel)
presentador = fabrica.panel(vista, navegador)
presentador.iniciar()
principales, extras = vista.ultima("mostrar_acciones")
assert [a.clave for a in principales] == ["rechazar", "aprobar"]   # director con horario pendiente
```

Además, `PruebasArquitectura` revisa que ningún archivo de `vistas/` importe `modelos`, `servicios`, `repositorios` o `reglas`: la vista es pasiva de verdad.

> Es la misma idea que con los repositorios: la aplicación usa SQLite y las pruebas usan repositorios en memoria. Con MVP, la aplicación usa la vista Tkinter y las pruebas usan una vista falsa.

---

## 4. Ventajas y desventajas

| Patrón | Ventajas | Desventajas |
|---|---|---|
| **MVC** | • Es el que menos cambia el proyecto.<br>• Es el más conocido y fácil de explicar.<br>• Agrega poco código. | • En Tkinter la vista y el controlador se vuelven a mezclar (los eventos `command=...` viven en los widgets).<br>• La vista lee el modelo directamente: queda acoplada a `Horario` y `SesionClase`.<br>• El controlador puede crecer demasiado.<br>• La lógica de presentación sigue siendo difícil de probar. |
| **MVP** | • **El más fácil de probar**: el presentador se prueba con una vista falsa, sin ventanas.<br>• **Encaja muy bien con Tkinter** (no necesita enlace de datos).<br>• Saca la lógica de `PanelPrincipal` a una clase sin Tkinter.<br>• Aprovecha la **inyección de dependencias** que ya usa el proyecto.<br>• El presentador se puede reutilizar si se cambia Tkinter por una web. | • Más código: interfaz de vista, presentador y muchos métodos pequeños.<br>• Cada vista necesita su presentador (relación 1 a 1).<br>• El presentador puede crecer mucho si no se divide.<br>• Más estructura para un proyecto pequeño. |
| **MVVM** | • El estado de la pantalla queda en una clase que se puede probar.<br>• Varias vistas pueden compartir un ViewModel.<br>• Ideal para tecnologías con enlace de datos (Vue, Angular, WPF, .NET MAUI). | • **Tkinter no tiene enlace de datos real**: habría que programar un sistema propio de avisos (patrón Observer).<br>• Más difícil de depurar, porque los cambios se propagan solos.<br>• Es el más complejo y el que menos aprovecha Tkinter. |

---

## 5. ¿Por qué escogimos MVP?

1. **Resuelve nuestro problema real.** En el primer avance el modelo ya estaba separado; lo que estaba mezclado era la pantalla. MVP sacó esa lógica (botones según el rol, texto de las celdas, opciones de vista) a los presentadores.
2. **Se puede probar.** El presentador no usa Tkinter, así que se prueba con una vista falsa, igual que ya probamos el generador con un repositorio en memoria.
3. **Funciona bien con Tkinter.** Tkinter no tiene enlace automático de datos. MVP no lo necesita: el presentador le dice a la vista qué mostrar.
4. **Sigue los principios que ya usamos:**
   - **Inversión de dependencias:** el presentador depende de la interfaz `VistaPanel`, no de Tkinter.
   - **Responsabilidad única:** la vista dibuja y el presentador decide.
5. **Prepara el futuro.** Si el sistema pasa a ser una página web, se cambia la vista y se reutiliza el presentador.

## 6. ¿Por qué NO escogimos los otros?

**¿Por qué no MVC?**
- En MVC la vista puede leer el modelo directamente, así que seguiría acoplada a clases como `Horario` y `SesionClase`.
- En Tkinter los eventos se escriben dentro de los widgets (`command=...`), y la vista y el controlador terminan otra vez en la misma clase, que es justo el problema que tenía `PanelPrincipal` en el primer avance.
- La lógica de presentación seguiría sin poder probarse sin abrir ventanas.

**¿Por qué no MVVM?**
- MVVM depende del **enlace automático de datos**, y Tkinter casi no lo tiene: solo `StringVar` e `IntVar` para valores simples. No sirve para la tabla del horario, la lista de carreras ni los botones que aparecen y desaparecen.
- Habría que programar nuestro propio sistema de avisos (patrón Observer), lo que agrega complejidad sin necesidad.
- MVVM tendría sentido si cambiáramos a una tecnología con enlace de datos (por ejemplo Vue o Angular en la web, o WPF en .NET).

## 7. ¿Por qué usamos Python y Tkinter?

- **Python** es el lenguaje de la asignatura y permite aplicar todos los conceptos de POO del curso: clases abstractas, herencia, polimorfismo, encapsulamiento e inyección de dependencias.
- **Tkinter viene incluido con Python**: no hay que instalar nada, y cualquiera del grupo o el profesor puede ejecutar el proyecto con `python main.py`.
- Para un sistema de escritorio como este es suficiente: login, tabla de horarios, ventana de gestión, botones y diálogos.
- **Limitación:** no tiene enlace de datos, y por eso descartamos MVVM.

---

## 8. Preguntas probables del profesor

**¿Cuál es la diferencia entre MVC y MVP?**
En MVC la vista puede leer el modelo directamente y el controlador solo recibe acciones. En MVP la vista nunca toca el modelo: todo pasa por el presentador, que le dice a la vista exactamente qué mostrar.

**¿Cuál es la diferencia entre MVP y MVVM?**
En MVP el presentador **le ordena** a la vista qué mostrar (`vista.mostrar_error(...)`). En MVVM el ViewModel **no conoce a la vista**: solo cambia sus propiedades y la vista se actualiza sola gracias al enlace de datos.

**¿Qué es una vista pasiva?**
Una vista que no toma decisiones: solo muestra lo que el presentador le manda y le avisa cuando el usuario hace algo (un clic, por ejemplo).

**¿Qué es el data binding (enlace de datos)?**
Una conexión automática entre un dato y un control de la pantalla: si el dato cambia, la pantalla se actualiza sola, sin escribir código para eso. Es la base de MVVM.

**¿Cómo se prueba el presentador?**
Se le pasa una vista falsa que solo guarda lo que recibe. Luego se comprueba, por ejemplo, que a un director con un horario pendiente el presentador le mandó los botones «Rechazar» y «Aprobar», o que un estudiante no recibe la tabla de un horario en edición.

**¿Cuál es la principal desventaja de MVP?**
Hay más código: una interfaz para la vista, el presentador y varios métodos pequeños. Pero se compensa con que la lógica se puede probar y queda ordenada.

**¿El modelo cambia con MVP?**
No. El modelo de Academa (`modelos/`, `servicios/`, `repositorios/`) no sabe que existe una interfaz. MVP solo organiza la parte visual.

**¿Qué pasaría si mañana el sistema fuera web?**
Con MVP se crea una vista web nueva y se reutiliza el presentador. Si se usara un framework con enlace de datos, como Vue o Angular, ahí sí convendría pasar a MVVM.

**¿Qué relación tiene con SOLID?**
- **Responsabilidad única:** la vista dibuja y el presentador decide.
- **Inversión de dependencias:** el presentador depende de la interfaz `VistaPanel`, no de Tkinter.
- **Sustitución de Liskov:** la vista falsa puede reemplazar a la de Tkinter sin que el presentador lo note.

---

## 9. Texto para decir al profesor

*"Elegimos MVP porque en nuestro proyecto el modelo ya estaba bien separado: las clases de horarios, restricciones y servicios no dependen de la interfaz. El problema estaba en la pantalla principal, que mezcla el dibujo con decisiones como qué botones ve cada usuario o qué texto va en cada celda. Con MVP esas decisiones pasan a un presentador y la vista solo muestra lo que el presentador le indica. La principal ventaja es que el presentador se puede probar sin abrir ventanas, igual que ya probamos el generador con un repositorio en memoria. No escogimos MVC porque en Tkinter la vista y el controlador terminan mezclándose otra vez, y la vista seguiría leyendo el modelo directamente. Tampoco escogimos MVVM porque necesita enlace automático de datos, y Tkinter casi no lo tiene; tendríamos que programarlo nosotros. La desventaja de MVP es que agrega más código, pero a cambio la lógica queda ordenada, se puede probar y, si más adelante el sistema pasa a la web, podemos reutilizar el mismo presentador."*

---

## Resumen de una línea por patrón

- **MVC:** simple, pero en Tkinter vista y controlador se mezclan → **no**.
- **MVP:** lógica en un presentador que se puede probar y encaja con Tkinter → **sí**.
- **MVVM:** necesita enlace de datos, que Tkinter no tiene → **no** (sí en la web).

## Prueba del flujo MVP para la exposición

```powershell
python -m unittest pruebas.test_presentadores.PruebasPresentadores.test_editar_sesion_evalua_antes_de_guardar -v
```

Durante la demostración, abre una sesión del horario en edición y cambia su franja.
El diálogo presenta la evaluación de las reglas antes de confirmar el cambio.
La prueba automatizada reproduce la interacción mediante una vista de prueba.
Puedes mostrar el resultado en la terminal y luego repetir la interacción en Tkinter.

## Recorrido de una edición de horario

El caso parte del doble clic en una sesión del horario. Participan la tabla Tkinter,
el presentador del panel, la fachada y los servicios de horarios. La siguiente
secuencia sirve para recorrer el código mientras se realiza la demostración.

| Paso | Clase o módulo | Responsabilidad |
| --- | --- | --- |
| 1 | `vistas/tabla_horario.py` | Recibir la interacción sobre la tabla |
| 2 | `presentadores/panel.py` | Preparar los datos de edición para la sesión seleccionada |
| 3 | `vistas/dialogos.py` | Mostrar las opciones y recoger los valores seleccionados |
| 4 | `servicios/fachada.py` | Canalizar la evaluación y la solicitud de modificación |
| 5 | `servicios/gestor_horarios.py` | Coordinar el cambio dentro del flujo de horarios |
| 6 | `reglas/restricciones.py` | Aplicar reglas de disponibilidad, espacio y simultaneidad |

### Abrir el diálogo

El presentador recibe la sesión seleccionada y pide sus opciones de edición.
Los datos que entrega a la vista incluyen el título, las alternativas de franja,
espacio y docente, y los valores actuales. El diálogo conserva la relación entre
las etiquetas legibles del selector y los identificadores usados por la aplicación.

### Evaluar una combinación

Al cambiar un selector, el diálogo lee los tres valores y llama a la función de
evaluación que recibió del presentador. La respuesta incluye los problemas y si
corresponden a reglas obligatorias. La vista transforma esos datos en avisos
visuales bajo Verificación.

### Solicitar el guardado

Guardar cambio es una acción posterior a la evaluación. Si hay reglas obligatorias
incumplidas, el diálogo pide confirmación. Si el administrador acepta, el horario
puede conservar el cambio para seguir editándolo, pero el flujo de envío exige
corregir los conflictos obligatorios. Este paso permite mostrar la diferencia
entre editar una propuesta y validar que está lista para revisión.

### Puntos para poner un breakpoint

| Punto | Qué mirar en el depurador |
| --- | --- |
| `DialogoEdicionSesion._valores` | Identificadores de franja, espacio y docente |
| `DialogoEdicionSesion._evaluar` | Problemas que devuelve la evaluación |
| `PresentadorPanel._mostrar_carrera` | Estado del horario y permiso de consulta |
| `DialogoEdicionSesion._guardar` | Confirmación cuando hay un problema obligatorio |

Cambie solamente la franja en una primera pasada. En otra, cambie también el aula
para observar cómo se agregan problemas a la evaluación. Al salir del depurador,
cierre el diálogo si quiere conservar la propuesta original.

### Prueba que acompaña este recorrido

```powershell
python -m unittest pruebas.test_presentadores.PruebasPresentadores.test_editar_sesion_evalua_antes_de_guardar -v
```

La prueba usa una vista de prueba para observar el intercambio con el presentador.
La demostración visual permite comprobar además cómo aparecen los avisos en Tkinter.
