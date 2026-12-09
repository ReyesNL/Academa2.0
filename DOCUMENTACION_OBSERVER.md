
# Documentación del patrón Observer - academia2.0

## 1. Descripción

Se implementó el patrón de diseño Observer en el sistema ACADEMA para gestionar la comunicación entre el gestor de horarios y los componentes interesados en recibir información sobre los eventos del sistema.

Este patrón permite notificar automáticamente los cambios sin que el gestor necesite conocer los detalles internos de cada observador.

## 2. Componentes implementados

### Evento
Representa una acción realizada dentro del sistema. Contiene información sobre el tipo de evento, carrera, usuario responsable, detalle y fecha.

### TipoEvento
Enumera los diferentes eventos que pueden producirse:

- GENERADO
- MODIFICADO
- ENVIADO
- APROBADO
- RECHAZADO
- NUEVA_VERSION
- DESCARTADO

### Observador
Define la interfaz que deben implementar los componentes interesados en recibir notificaciones.

### Notificador
Mantiene la lista de observadores y proporciona los métodos:

- suscribir()
- desuscribir()
- notificar()

### Bitacora
Implementa Observer para registrar los eventos producidos en el sistema mediante el repositorio correspondiente.

### CentroNotificaciones
Implementa Observer para generar notificaciones dirigidas a los usuarios interesados en determinados eventos.

## 3. Integración con GestorHorarios

La clase GestorHorarios hereda de Notificador, permitiendo emitir eventos cuando se realizan operaciones relacionadas con la gestión de horarios.

Entre las operaciones notificadas se encuentran:

- Generación de propuestas.
- Modificación de sesiones.
- Envío a revisión.
- Aprobación de horarios.
- Rechazo de propuestas.
- Creación de nuevas versiones.
- Descarte de horarios.

## 4. Registro de observadores

En main.py se realiza la conexión de los observadores mediante suscripción:

    gestor.suscribir(bitacora)
    gestor.suscribir(notificaciones)

De esta manera, ambos componentes reciben los eventos emitidos por GestorHorarios.

## 5. Ventajas de la implementación

- Desacoplamiento entre el gestor y los observadores.
- Facilidad para incorporar nuevos observadores.
- Centralización de las notificaciones de eventos.
- Registro de actividades para consultar el historial.
- Mejor organización y mantenimiento del código.

## 6. Conclusión

La implementación del patrón Observer permite que ACADEMA mantenga informados a los componentes interesados sobre las operaciones realizadas en la gestión de horarios, favoreciendo una arquitectura modular, extensible y organizada.
