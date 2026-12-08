# Patrón Factory Method en ACADEMA

## 1. Introducción

ACADEMA utiliza el patrón de diseño **Factory Method** para crear diferentes tipos de usuarios según el rol que desempeñan dentro del sistema.

Este patrón pertenece a los patrones creacionales y permite delegar la creación de objetos, evitando que el resto de la aplicación tenga que conocer todos los detalles necesarios para construirlos.

## 2. ¿Qué problema resuelve?

ACADEMA trabaja con diferentes tipos de usuarios, cada uno con responsabilidades y permisos particulares.

Por ejemplo:

- Administrador.
- Director.
- Docente.
- Estudiante.

Cada tipo de usuario puede necesitar información y comportamientos diferentes.

Si la creación de estos objetos se realizara mediante múltiples condiciones `if` distribuidas por el sistema, el código sería más difícil de mantener y ampliar.

Factory Method permite centralizar la creación de los usuarios correspondientes a cada rol.

## 3. Aplicación en ACADEMA

La implementación del patrón se encuentra en:

`servicios/usuarios.py`

Su responsabilidad es crear el tipo de usuario adecuado según el rol solicitado.

De esta manera, el sistema puede obtener usuarios con sus características correspondientes sin repetir las condiciones de creación en diferentes partes de la aplicación.

## 4. Funcionamiento general

El proceso de creación puede entenderse mediante los siguientes pasos:

1. El sistema recibe la información del usuario y su rol.
2. El mecanismo de creación identifica el tipo de usuario solicitado.
3. Se construye el objeto correspondiente al rol.
4. El usuario creado queda disponible para las operaciones del sistema.

La creación se encuentra separada de los componentes que posteriormente utilizan al usuario.

## 5. Relación con los roles y permisos

Los usuarios de ACADEMA tienen diferentes responsabilidades.

Por ejemplo:

- El administrador puede realizar operaciones de administración y generación.
- El director participa en la revisión y aprobación de horarios.
- El docente consulta información relacionada con su actividad académica.
- El estudiante puede consultar los horarios disponibles.

Factory Method permite crear el objeto adecuado para cada rol, mientras que los permisos y comportamientos determinan las operaciones que puede realizar.

## 6. Ventajas de utilizar Factory Method

- **Centralización:** organiza la creación de los diferentes tipos de usuarios.
- **Mantenimiento:** evita repetir la lógica de creación.
- **Extensibilidad:** facilita incorporar nuevos tipos de usuarios.
- **Separación de responsabilidades:** distingue la creación de objetos de su utilización.
- **Organización:** permite mantener una estructura más clara para administrar los roles.

## 7. Ejemplo de uso

Supongamos que se necesita crear un usuario con el rol de director.

En lugar de construir manualmente el objeto en cada componente de la aplicación, se utiliza el mecanismo de creación de usuarios de ACADEMA.

El sistema obtiene el tipo de usuario correspondiente y puede trabajar con sus características y permisos.

Este mismo principio se aplica a los demás roles.

## 8. Relación con otros componentes

| Componente | Responsabilidad |
|---|---|
| `servicios/usuarios.py` | Gestiona la creación de los tipos de usuario. |
| Clases de usuarios | Representan los diferentes roles del sistema. |
| Sistema de permisos | Determina las operaciones permitidas para cada rol. |
| Gestor de horarios | Utiliza la información del usuario para controlar determinadas operaciones. |

## 9. Conclusión

El patrón Factory Method permite organizar la creación de usuarios en ACADEMA según sus roles.

Su implementación evita distribuir la lógica de construcción por diferentes partes del sistema y facilita la incorporación de nuevos tipos de usuarios.

De esta manera, se mantiene una separación entre la creación de objetos y las operaciones que estos pueden realizar.
