# Patrón Builder en ACADEMA

## 1. Introducción

ACADEMA utiliza el patrón de diseño **Builder** para construir paso a paso el catálogo de datos de ejemplo utilizado por el sistema.

Este patrón pertenece a los patrones creacionales y permite separar el proceso de construcción de un objeto complejo de su representación final.

En lugar de realizar toda la construcción mediante una única operación extensa, Builder organiza el proceso en diferentes pasos.

## 2. ¿Qué problema resuelve?

ACADEMA necesita disponer de un catálogo académico con información organizada para que el sistema pueda trabajar.

Este catálogo contiene elementos relacionados con la estructura académica, como facultades, carreras, materias, docentes y otros datos necesarios para la planificación.

Construir toda esta información en un único bloque de código dificultaría su organización y mantenimiento.

Builder permite dividir la construcción en pasos independientes y mantener un orden definido.

## 3. Aplicación en ACADEMA

La implementación del patrón se encuentra en:

`datos/constructor.py`

En ACADEMA, Builder permite construir el catálogo de ejemplo de manera progresiva.

El proceso utiliza un director que define el orden de los pasos de construcción.

Esto permite organizar la creación de los diferentes elementos del catálogo sin concentrar todo el procedimiento en una sola operación.

## 4. Funcionamiento general

El proceso de construcción puede entenderse mediante los siguientes pasos:

1. Se inicia el proceso de construcción del catálogo.
2. El director establece el orden de las operaciones.
3. Se ejecutan los pasos necesarios para incorporar los datos académicos.
4. Se construyen progresivamente los diferentes elementos.
5. Se obtiene el catálogo de ejemplo preparado para utilizarse en ACADEMA.

La construcción se realiza de manera organizada y siguiendo una secuencia establecida.

## 5. Función del director

Una característica importante de Builder es la participación de un director.

El director establece el orden en el que deben ejecutarse los pasos de construcción.

En ACADEMA, esta responsabilidad permite coordinar la preparación del catálogo de ejemplo sin tener que colocar toda la secuencia directamente en los componentes que utilizan los datos.

## 6. Ventajas de utilizar Builder

- **Organización:** divide la construcción en diferentes pasos.
- **Mantenimiento:** facilita modificar el proceso de construcción.
- **Legibilidad:** permite comprender mejor cómo se prepara el catálogo.
- **Separación de responsabilidades:** distingue la coordinación de los pasos de su ejecución.
- **Reutilización:** permite aprovechar el proceso de construcción en diferentes contextos compatibles.

## 7. Ejemplo de uso

Supongamos que ACADEMA necesita preparar su catálogo de ejemplo para iniciar la aplicación.

En lugar de construir todos los datos académicos mediante una única operación extensa, utiliza el proceso organizado por Builder.

El director establece la secuencia de construcción y los diferentes pasos permiten preparar progresivamente la información necesaria.

Al finalizar, el sistema dispone de un catálogo de ejemplo que puede utilizar durante sus operaciones.

## 8. Relación con otros componentes

| Componente | Responsabilidad |
|---|---|
| `datos/constructor.py` | Contiene la implementación relacionada con la construcción del catálogo. |
| Director | Define el orden de los pasos de construcción. |
| Catálogo académico | Contiene la información preparada para utilizarse en el sistema. |
| `main.py` | Participa en la composición e inicialización de la aplicación. |

## 9. Diferencia entre Builder y Factory Method

Aunque ambos son patrones creacionales, resuelven problemas diferentes.

| Factory Method | Builder |
|---|---|
| Se enfoca en crear el tipo de objeto adecuado. | Se enfoca en construir un objeto mediante varios pasos. |
| En ACADEMA crea usuarios según su rol. | En ACADEMA construye el catálogo de ejemplo. |
| Está en `servicios/usuarios.py`. | Está en `datos/constructor.py`. |

## 10. Conclusión

El patrón Builder permite organizar la construcción del catálogo de ejemplo de ACADEMA mediante una secuencia de pasos coordinados por un director.

Su implementación facilita mantener ordenado el proceso de preparación de los datos académicos y separa la construcción de la utilización posterior del catálogo.
