
# Documentación del patrón Proxy - Academia2.0

## 1. Descripción

ACADEMA implementa el patrón de diseño Proxy para controlar el acceso a las operaciones relacionadas con la gestión de horarios.

El patrón Proxy proporciona un intermediario entre el usuario y el servicio real, permitiendo verificar los permisos antes de ejecutar determinadas operaciones.

En este proyecto, esta responsabilidad se encuentra en la clase ProxyGestorHorarios.

## 2. Componentes principales

### ServicioHorarios

Es una clase abstracta que define las operaciones disponibles para la gestión de horarios.

Establece una interfaz común para el gestor real y su intermediario.

### GestorHorarios

Es el servicio real encargado de ejecutar las operaciones del sistema, como generar, modificar, aprobar y descartar horarios.

### ProxyGestorHorarios

Es el intermediario que implementa la interfaz ServicioHorarios y mantiene una referencia privada al servicio real.

Antes de delegar determinadas operaciones, verifica si el usuario cuenta con los permisos necesarios.

## 3. Control de acceso

La clase ProxyGestorHorarios utiliza el método estático _exigir() para comprobar si una operación está permitida.

Si el usuario no dispone de los permisos necesarios, se genera una excepción PermissionError.

Entre las operaciones protegidas se encuentran:

- Generar horarios.
- Generar horarios para todas las carreras visibles.
- Modificar sesiones.
- Deshacer modificaciones.
- Enviar horarios a revisión.
- Aprobar horarios.
- Rechazar horarios.
- Crear nuevas versiones.
- Descartar propuestas.

## 4. Ejemplo de funcionamiento

Cuando un usuario intenta generar un horario, ProxyGestorHorarios verifica sus permisos mediante:

    self._exigir(
        usuario.puede_generar(),
        "Solo el administrador puede generar horarios"
    )

Si la comprobación es satisfactoria, la solicitud se delega al gestor real:

    return self.__servicio.generar(
        usuario,
        carrera,
        regenerar,
        estrategia
    )

De esta manera, el gestor real no necesita implementar nuevamente las comprobaciones de acceso del Proxy.

## 5. Ventajas de la implementación

- Control centralizado de permisos.
- Separación entre seguridad y lógica de negocio.
- Reutilización de la interfaz ServicioHorarios.
- Protección de operaciones sensibles.
- Facilidad de mantenimiento y extensión.

## 6. Integración en ACADEMA

La integración se realiza en la raíz de composición de la aplicación, ubicada en main.py.

Primero se crea el gestor real:

    gestor = GestorHorarios(...)

Posteriormente se envuelve mediante el Proxy:

    ProxyGestorHorarios(gestor)

Finalmente, el servicio protegido se entrega a la fachada de la aplicación.

## 7. Conclusión

La implementación del patrón Proxy permite controlar el acceso a las funcionalidades de gestión de horarios de ACADEMA.

Gracias a este intermediario, las verificaciones de permisos se mantienen separadas de la lógica principal del gestor, favoreciendo una arquitectura más organizada, segura y mantenible.
