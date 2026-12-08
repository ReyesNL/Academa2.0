# Patrón Command en ACADEMA

## 1. Introducción

ACADEMA utiliza el patrón de diseño **Command** para representar las operaciones de modificación de horarios como acciones independientes.

Este patrón pertenece a los patrones de comportamiento y permite encapsular una solicitud dentro de un objeto, separando la acción que se desea realizar de quien la solicita.

Una de sus principales ventajas es que permite organizar las operaciones y facilitar su ejecución y reversión.

## 2. ¿Qué problema resuelve?

Durante la planificación académica pueden surgir situaciones en las que sea necesario modificar una sesión de un horario.

Por ejemplo:

- Cambiar el aula asignada.
- Modificar la franja horaria.
- Cambiar la asignación de una sesión.
- Deshacer una modificación realizada anteriormente.

Si todas estas operaciones estuvieran implementadas directamente dentro de un único componente, sería más difícil mantenerlas y administrar su historial.

El patrón Command permite representar las modificaciones como comandos independientes.

## 3. Aplicación en ACADEMA

ACADEMA utiliza el patrón Command mediante las operaciones de modificación de sesiones y el historial de comandos administrado por `GestorHorarios`.

Cuando se solicita modificar una sesión, el gestor ejecuta un objeto de comando denominado `ComandoModificarSesion`.

Además, mantiene un historial de comandos organizado por carrera, lo que permite gestionar las modificaciones realizadas y ejecutar operaciones de deshacer.

## 4. Componentes principales

### 4.1. Comando de modificación

`ComandoModificarSesion` representa una operación de modificación sobre una sesión del horario.

Su responsabilidad consiste en encapsular la acción que se desea realizar, evitando que el gestor tenga que concentrar directamente todos los detalles de esa modificación.

### 4.2. GestorHorarios

`GestorHorarios` coordina la ejecución de los comandos.

Entre sus responsabilidades se encuentran:

- Recibir las solicitudes de modificación.
- Ejecutar el comando correspondiente.
- Mantener el historial de comandos por carrera.
- Guardar los cambios en el repositorio.
- Permitir deshacer modificaciones.

### 4.3. Historial de comandos

El historial permite conservar las operaciones realizadas para gestionar su reversión.

En ACADEMA, el historial se organiza por carrera, evitando mezclar las modificaciones correspondientes a diferentes carreras.

## 5. Funcionamiento general

El proceso de modificación puede entenderse mediante los siguientes pasos:

1. El usuario solicita modificar una sesión.
2. La solicitud llega al `GestorHorarios`.
3. El gestor crea y ejecuta un `ComandoModificarSesion`.
4. La operación se incorpora al historial correspondiente.
5. El gestor guarda el horario actualizado en el repositorio.
6. Se notifica el evento correspondiente a los observadores suscritos.

Cuando el usuario solicita deshacer una modificación:

1. El gestor consulta el historial de comandos de la carrera.
2. Comprueba si existe una operación que pueda deshacerse.
3. Ejecuta la operación de reversión correspondiente.
4. Guarda el horario actualizado.
5. Notifica el cambio realizado.

## 6. Relación con el patrón Observer

Command y Observer participan en diferentes responsabilidades dentro de ACADEMA.

- **Command:** representa y administra las operaciones de modificación.
- **Observer:** permite comunicar los eventos producidos durante esas operaciones.

Por ejemplo, después de modificar una sesión, el gestor puede notificar el evento `MODIFICADO` a los observadores suscritos.

Esto permite que componentes como la bitácora y el centro de notificaciones reaccionen ante los cambios sin tener que formar parte del comando.

## 7. Ventajas de utilizar Command

La implementación de este patrón aporta varias ventajas:

- **Organización:** cada operación puede representarse mediante un comando.
- **Separación de responsabilidades:** el gestor coordina las operaciones sin concentrar toda su implementación.
- **Reversibilidad:** facilita implementar operaciones para deshacer modificaciones.
- **Mantenimiento:** permite modificar las acciones sin afectar directamente a todos los componentes que las solicitan.
- **Historial:** permite administrar las operaciones realizadas durante la edición de horarios.

## 8. Ejemplo de uso

Supongamos que una carrera tiene una sesión académica asignada a un aula determinada.

El usuario decide cambiar esa sesión a otra aula disponible.

ACADEMA ejecuta un `ComandoModificarSesion`, registra la operación en el historial correspondiente y guarda el horario actualizado.

Si posteriormente el usuario decide que el cambio no fue conveniente, puede utilizar la operación de deshacer para revertir la modificación.

De esta manera, el sistema facilita la edición de horarios sin perder la posibilidad de recuperar el estado anterior.

## 9. Relación con otros componentes

| Componente | Responsabilidad |
|---|---|
| `ComandoModificarSesion` | Representa la modificación de una sesión. |
| `GestorHorarios` | Coordina la ejecución y reversión de comandos. |
| Historial de comandos | Conserva las operaciones por carrera. |
| Repositorio | Guarda los cambios realizados en los horarios. |
| Observer | Comunica los eventos producidos por las modificaciones. |

## 10. Conclusión

El patrón Command permite que ACADEMA gestione las modificaciones de horarios mediante operaciones encapsuladas e independientes.

Su integración con `GestorHorarios` facilita mantener un historial de modificaciones y ejecutar acciones para deshacer cambios.

Esto mejora la organización del sistema y proporciona mayor control durante el proceso de edición de los horarios académicos.
