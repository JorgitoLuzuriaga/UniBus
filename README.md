# UniBus

## Sistema de gestión, reservación y monitoreo vehicular de la Universidad Nacional de Loja

UniBus es un sistema web integrado con tecnologías IoT, orientado a mejorar la organización, gestión y control operativo del transporte institucional de la Universidad Nacional de Loja.

## Objetivo

Desarrollar un sistema de software integrado con tecnologías IoT que facilite la gestión de vehículos y conductores, la reservación de unidades, la coordinación de los participantes y el monitoreo de la disponibilidad vehicular, contribuyendo a mejorar la organización y el control operativo del transporte institucional.

## Funcionalidades principales

### Gestión administrativa

- Gestión de usuarios y roles.
- Autenticación y control de acceso.
- Gestión de vehículos institucionales.
- Gestión de conductores.
- Asociación de conductores y vehículos.
- Gestión y consulta de estados operativos.

### Gestión de reservaciones

- Registro y cancelación de solicitudes.
- Consulta de disponibilidad vehicular.
- Gestión de propuestas de asignación.
- Aceptación o rechazo de asignaciones por parte del conductor.
- Aprobación o rechazo de reservaciones.
- Confirmación de participación mediante enlaces de invitación.
- Consolidación de la cantidad de pasajeros.
- Gestión de notificaciones.

### Monitoreo vehicular mediante IoT

- Identificación de vehículos institucionales.
- Detección de movimientos de entrada y salida.
- Registro de fechas y horas de los movimientos.
- Consulta de la ubicación institucional del vehículo.
- Historial de movimientos vehiculares.
- Cálculo del tiempo de permanencia fuera de las instalaciones.

## Roles del sistema

| Rol | Responsabilidad |
|---|---|
| Administrador | Gestionar usuarios, vehículos, conductores, reservaciones y asignaciones. |
| Solicitante | Registrar solicitudes de reservación y consultar su estado. |
| Conductor | Gestionar sus propuestas de asignación y reportar las condiciones operativas del vehículo. |
| Participante | Confirmar o rechazar su participación mediante un enlace de acceso temporal. |

## Tecnologías

| Componente | Tecnología |
|---|---|
| Frontend | React, TypeScript |
| Backend | Django, Django REST Framework |
| Base de datos | PostgreSQL |
| Autenticación | JWT |
| Microcontrolador | ESP32 |
| Identificación vehicular | RFID |
| Detección de movimientos | Sensores infrarrojos |
| Comunicación IoT | MQTT |
| Broker MQTT | Eclipse Mosquitto |
| Contenedores | Docker |
| Control de versiones | Git y GitHub |
| Gestión del proyecto | Jira |

## Arquitectura del sistema

UniBus se organiza en cuatro capas principales:

- **Presentación:** interfaces web para la interacción con los usuarios.
- **Aplicación:** procesamiento de solicitudes, reglas de negocio y servicios del sistema.
- **Persistencia:** almacenamiento y gestión de la información.
- **Subsistema IoT:** identificación vehicular, detección de movimientos y transmisión de eventos.

La comunicación entre los componentes web se realiza mediante una API REST, mientras que el subsistema IoT utiliza MQTT para transmitir los eventos vehiculares.

## Metodología de desarrollo

El proyecto emplea la metodología **Feature-Driven Development (FDD)**, complementada con un modelo de desarrollo iterativo e incremental.

El desarrollo se organiza mediante los siguientes procesos:

1. Desarrollo de un modelo general.
2. Construcción de una lista de funcionalidades.
3. Planificación por funcionalidad.
4. Diseño por funcionalidad.
5. Construcción por funcionalidad.

La planificación y el seguimiento de las actividades se realizan mediante Jira.

## Calidad del software

El proyecto considera el modelo de calidad del producto software establecido en ISO/IEC 25010:2011, priorizando las siguientes características:

- **Idoneidad funcional:** garantizar el cumplimiento y la corrección de las funcionalidades establecidas.
- **Compatibilidad:** garantizar el intercambio de información y el funcionamiento integrado de los componentes del sistema.

## Estado del proyecto

**En desarrollo.**

- [x] Definición del alcance.
- [x] Levantamiento de requisitos.
- [x] Modelado y diseño del sistema.
- [x] Definición de la arquitectura.
- [ ] Implementación completa de la gestión administrativa.
- [ ] Implementación completa de la gestión de reservaciones.
- [ ] Implementación del subsistema IoT.
- [ ] Integración de los componentes.
- [ ] Pruebas y evaluación de calidad.
- [ ] Despliegue del sistema.
- [ ] Elaboración del manual de usuario.

## Equipo de desarrollo

- Isauro Rivera
- Jossibel Anahí Pérez
- Jorge Luzuriaga
- Mateo Chamba
- María Chuico

## Información académica

- **Institución:** Universidad Nacional de Loja.
- **Facultad:** Facultad de la Energía, las Industrias y los Recursos Naturales No Renovables.
- **Carrera:** Computación.
- **Asignatura:** Procesos de Software.
- **Ciclo:** Sexto.
- **Proyecto:** Trabajo Final de Asignatura (TFA).

---

**UniBus — Gestión inteligente del transporte institucional.**
