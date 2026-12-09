# Patrón Strategy en ACADEMIA2.0

## 1. Introducción

ACADEMA implementa el patrón de diseño **Strategy** para permitir diferentes formas de distribuir las sesiones académicas durante la generación de horarios.

Este patrón pertenece a los patrones de comportamiento y permite definir diferentes algoritmos para realizar una tarea, manteniendo una interfaz común para utilizarlos.

En lugar de depender de una única forma de distribución, el sistema permite seleccionar una estrategia según las necesidades de planificación académica.

## 2. ¿Qué problema resuelve?

La generación de horarios académicos puede tener diferentes objetivos.

Por ejemplo:

- Distribuir las sesiones de manera equilibrada.
- Agrupar las actividades en menos franjas.
- Dar prioridad a las jornadas de la mañana.

Utilizar un único criterio de distribución limitaría las posibilidades de organización de los horarios.

El patrón Strategy permite ofrecer distintas alternativas sin tener que reescribir el generador para cada una.

## 3. Aplicación en ACADEMA

ACADEMA permite seleccionar una estrategia al momento de generar un horario.

Las alternativas disponibles son:

| Estrategia       | Objetivo general                                               |
| ---------------- | -------------------------------------------------------------- |
| Equilibrada      | Buscar una distribución equilibrada de las sesiones.           |
| Compacta         | Favorecer una distribución más concentrada de las actividades. |
| Prioriza mañanas | Dar preferencia a las franjas de la jornada matutina.          |

Estas estrategias representan diferentes criterios de distribución. Su selección permite orientar la generación del horario según las necesidades de la carrera.

## 4. Funcionamiento general

El funcionamiento del patrón puede entenderse mediante los siguientes pasos:

1. El usuario solicita generar un horario.
2. El sistema presenta las estrategias disponibles.
3. El usuario selecciona una alternativa.
4. El generador utiliza la estrategia seleccionada para orientar la distribución de las sesiones.
5. El sistema comprueba las restricciones y valida el horario generado.
6. Se obtiene una propuesta de horario que puede revisarse posteriormente.

La estrategia seleccionada influye en la distribución, mientras que las restricciones y validaciones determinan si las asignaciones son aceptables.

## 5. Relación con el generador de horarios

El patrón Strategy trabaja junto con el proceso de generación de horarios.

El generador se encarga de construir una propuesta, mientras que la estrategia proporciona un criterio para orientar la distribución de las sesiones.

Es importante distinguir ambas responsabilidades:

- **Generador:** realiza el proceso de construcción del horario.
- **Strategy:** representa el criterio de distribución seleccionado.
- **Validador:** comprueba que el horario cumpla las restricciones correspondientes.

De esta manera, se separa la lógica de generación de los diferentes criterios de distribución.

## 6. Ventajas de utilizar Strategy

La implementación de este patrón aporta varias ventajas:

- **Flexibilidad:** permite ofrecer diferentes formas de distribución.
- **Separación de responsabilidades:** evita concentrar todos los criterios en un único algoritmo.
- **Mantenibilidad:** facilita modificar o mejorar una estrategia sin tener que rediseñar todo el sistema.
- **Extensibilidad:** permite incorporar nuevas alternativas de distribución.
- **Reutilización:** las estrategias pueden utilizarse dentro del mismo proceso de generación.

## 7. Ejemplo de uso

Un caso de uso sería la generación del horario de Ingeniería en Software.

El administrador puede seleccionar:

- Equilibrada, si desea una distribución equilibrada de las sesiones.
- Compacta, si prefiere concentrar las actividades.
- Prioriza mañanas, si desea favorecer las franjas matutinas.

El sistema utiliza la alternativa seleccionada para orientar la planificación.

## 8. Relación con otros componentes

Strategy no trabaja de manera aislada. Forma parte de un conjunto de componentes que participan en la planificación académica.

| Componente                 | Responsabilidad                                         |
| -------------------------- | ------------------------------------------------------- |
| Generador de horarios      | Construye la propuesta de horario.                      |
| Estrategia de distribución | Define el criterio de distribución utilizado.           |
| Restricciones              | Representan las condiciones que deben respetarse.       |
| Validador                  | Comprueba los conflictos y las condiciones del horario. |
| Gestor de horarios         | Coordina las operaciones relacionadas con los horarios. |

## 9. Conclusión

El patrón Strategy permite que ACADEMA ofrezca diferentes criterios para organizar las sesiones académicas sin depender de una única forma de distribución.

Su implementación mejora la flexibilidad del generador y facilita la evolución del sistema, permitiendo incorporar nuevas estrategias de planificación cuando sea necesario.

Así, ACADEMA puede adaptarse a diferentes necesidades de organización académica manteniendo separadas las responsabilidades de generación, distribución y validación.
