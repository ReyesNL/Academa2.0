# Patrón State en ACADEMA

## 1. Introducción

ACADEMA utiliza el patrón de diseño **State** para administrar los diferentes estados por los que puede pasar un horario académico durante su ciclo de vida.

Este patrón pertenece a los patrones de comportamiento. Permite representar los estados de un objeto y controlar cómo cambia su comportamiento dependiendo del estado actual.

## 2. ¿Qué problema resuelve?

Un horario académico no permanece siempre en la misma condición.

Durante su administración puede estar en edición, enviarse a revisión, ser aprobado o ser rechazado.

Si estas condiciones se manejaran únicamente mediante comprobaciones dispersas por el sistema, sería más difícil controlar las operaciones permitidas en cada situación.

El patrón State permite organizar el comportamiento asociado a los diferentes estados del horario.

## 3. Aplicación en ACADEMA

ACADEMA contempla los siguientes estados principales:

| Estado | Descripción |
|---|---|
| En edición | El horario se encuentra en proceso de elaboración o modificación. |
| Pendiente | El horario ha sido enviado para revisión. |
| Aprobado | El horario ha superado el proceso de aprobación. |
| Rechazado | El horario no ha sido aprobado y requiere correcciones. |

Cada estado representa una etapa diferente dentro del proceso de gestión académica.

## 4. Ciclo de vida del horario

El ciclo de vida permite comprender cómo puede cambiar la situación de un horario.

Un flujo general es el siguiente:

1. El horario se encuentra en edición.
2. Cuando se envía a revisión, pasa al estado pendiente.
3. Si cumple las condiciones de aprobación, puede pasar al estado aprobado.
4. Si no es aceptado, pasa al estado rechazado.
5. Después del rechazo, puede regresar a edición para realizar correcciones.

Un horario aprobado también puede servir como punto de partida para generar una nueva versión.

## 5. Transiciones entre estados

Las transiciones representan los cambios permitidos entre las diferentes etapas.

| Estado actual | Operación | Estado resultante |
|---|---|---|
| En edición | Enviar a revisión | Pendiente |
| Pendiente | Aprobar | Aprobado |
| Pendiente | Rechazar | Rechazado |
| Rechazado | Volver a editar | En edición |

Estas transiciones permiten mantener un flujo organizado durante la revisión de los horarios.

## 6. Relación con las validaciones

El cambio de estado no depende únicamente de una solicitud del usuario.

ACADEMA también considera las condiciones del horario antes de permitir determinadas operaciones.

Por ejemplo, para enviar un horario a revisión o aprobarlo, el sistema exige que no existan conflictos graves.

Esto evita que una propuesta que incumple condiciones obligatorias avance directamente a una etapa final.

## 7. Ventajas de utilizar State

- **Organización:** permite identificar claramente la situación de cada horario.
- **Control:** ayuda a determinar qué operaciones corresponden a cada etapa.
- **Mantenibilidad:** facilita administrar los cambios de estado.
- **Consistencia:** permite establecer un flujo definido de revisión y aprobación.
- **Extensibilidad:** facilita incorporar nuevas etapas si el sistema lo necesita.

## 8. Ejemplo de uso

Supongamos que el director de una carrera recibe un horario para revisión.

El horario se encuentra inicialmente en edición. Después de ser enviado, pasa a pendiente.

El director revisa la propuesta y detecta que necesita correcciones, por lo que la rechaza.

El horario pasa al estado rechazado y posteriormente puede volver a edición para que se realicen los ajustes correspondientes.

Este proceso permite administrar la revisión académica de manera ordenada.

## 9. Conclusión

El patrón State permite organizar el ciclo de vida de los horarios académicos en ACADEMA.

Gracias a sus diferentes estados, el sistema puede controlar el proceso de edición, revisión, aprobación y rechazo.

Esto contribuye a mantener un flujo de trabajo coherente y facilita la administración de los horarios.
