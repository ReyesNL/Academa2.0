# Patrón Facade en ACADEMA

## 1. Introducción

ACADEMA utiliza el patrón de diseño **Facade** para simplificar el acceso a los diferentes servicios que forman parte del sistema.

Este patrón pertenece a los patrones estructurales y proporciona una interfaz unificada para interactuar con un conjunto de componentes internos.

Su objetivo es reducir la complejidad que otros componentes deben conocer para utilizar las funcionalidades del sistema.

## 2. ¿Qué problema resuelve?

ACADEMA está compuesto por diferentes módulos y servicios que trabajan conjuntamente.

Por ejemplo:

- Gestión de horarios.
- Gestión de usuarios.
- Administración académica.
- Validación de restricciones.
- Operaciones relacionadas con la planificación.

Si cada parte de la interfaz tuviera que comunicarse directamente con todos estos componentes, aumentaría el acoplamiento y sería más difícil mantener la aplicación.

Facade permite ofrecer un punto de acceso organizado para utilizar las funcionalidades del sistema.

## 3. Aplicación en ACADEMA

ACADEMA utiliza `FachadaAcadema` como parte de su organización arquitectónica.

La fachada proporciona un punto de entrada para acceder a las operaciones y servicios del sistema, evitando que los componentes externos tengan que conocer todos los detalles de su implementación interna.

De esta manera, la interfaz puede trabajar con una estructura más sencilla.

## 4. Funcionamiento general

El funcionamiento del patrón puede entenderse mediante los siguientes pasos:

1. Un componente de la aplicación necesita realizar una operación.
2. La solicitud llega a la fachada.
3. La fachada coordina el acceso a los servicios correspondientes.
4. Los componentes internos realizan las operaciones necesarias.
5. La respuesta se devuelve al componente que realizó la solicitud.

La fachada actúa como intermediaria entre los componentes que utilizan el sistema y los servicios internos.

## 5. Relación con la arquitectura MVP

El patrón Facade complementa la arquitectura MVP utilizada en ACADEMA.

En esta arquitectura:

- **Model:** contiene los datos y la lógica del sistema.
- **View:** presenta la interfaz gráfica.
- **Presenter:** coordina la interacción entre la vista y el modelo.

La fachada facilita el acceso del resto de la aplicación a los servicios del sistema, ayudando a mantener una separación entre la interfaz y la implementación interna.

## 6. Integración con Proxy

ACADEMA también utiliza el patrón Proxy junto con Facade.

En la construcción de la aplicación, `ProxyGestorHorarios` se entrega a `FachadaAcadema` para que las operaciones relacionadas con los horarios pasen por el intermediario encargado de comprobar los permisos correspondientes.

Esto permite combinar dos responsabilidades:

- **Facade:** simplifica el acceso a los servicios.
- **Proxy:** controla el acceso a determinadas operaciones.

Ambos patrones trabajan juntos, pero resuelven problemas diferentes.

## 7. Ventajas de utilizar Facade

- **Simplicidad:** ofrece un punto de acceso organizado a los servicios.
- **Desacoplamiento:** reduce la dependencia directa de los componentes externos respecto a los módulos internos.
- **Mantenibilidad:** permite modificar componentes internos sin obligar a todos los consumidores a conocer esos cambios.
- **Organización:** facilita la comunicación entre las diferentes partes de la aplicación.
- **Integración:** permite coordinar servicios que trabajan conjuntamente.

## 8. Ejemplo de uso

Supongamos que el usuario necesita consultar información de un horario académico.

En lugar de tener que conocer cómo se comunican internamente todos los servicios involucrados, la aplicación puede utilizar la fachada como punto de acceso.

La fachada coordina la operación con los componentes correspondientes y permite que el resto de la aplicación trabaje de una manera más sencilla.

## 9. Conclusión

El patrón Facade permite simplificar la comunicación con los diferentes servicios de ACADEMA mediante una interfaz unificada.

Su integración ayuda a organizar la arquitectura, reducir el acoplamiento y facilitar el mantenimiento del sistema.

Además, su combinación con Proxy permite ofrecer un acceso más organizado sin perder el control de los permisos.
