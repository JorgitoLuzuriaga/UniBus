# UniBus

Sistema de gestión de transporte de la Universidad Nacional de Loja. Un solicitante pide un vehículo, el administrador gestiona la flota y el conductor confirma el viaje. Quien va a viajar no crea una cuenta: responde por un enlace.

Sitio publicado: https://gestion-transporte-unl.onrender.com

La rama que Render despliega es `develop`.

## Cuentas y contraseñas

Este archivo no incluye contraseñas. Nadie debe escribir la suya aquí, ni en el código, ni en un commit.

Cada persona crea la suya:

1. En local, la primera cuenta de administrador se crea con este comando, dentro de la carpeta `gestion_vehicular`:

```powershell
python manage.py createsuperuser
```

2. El comando pregunta el correo y la contraseña. Usa tu correo `@unl.edu.ec` y una clave de al menos 8 caracteres. No uses solo números ni una palabra común. Esa clave queda solo en tu base de datos.

3. Los demás compañeros abren http://127.0.0.1:8000/registrarse/ y se registran con su propio correo institucional y su propia contraseña.

4. El administrador entra a http://127.0.0.1:8000/admin/ y asigna a cada cuenta el rol **Solicitante** o **Conductor**. Hasta entonces la persona puede iniciar sesión, pero ve una pantalla de espera.

En el sitio publicado el registro es el mismo, en https://gestion-transporte-unl.onrender.com/registrarse/. El administrador asigna el rol desde el admin de Django.

## Cómo está organizado

```
UniBus/
├── requirements.txt          Dependencias de Python
├── docs/requerimientos/      Requisitos y diagramas
└── gestion_vehicular/
    ├── manage.py
    ├── db.sqlite3            Base local. No se sube a Git
    ├── gestion_vehicular/    Configuración de Django (settings, wsgi)
    └── core/
        ├── models.py         Cuentas, vehículos, solicitudes, participaciones
        ├── views.py          Pantallas y flujo de invitación
        ├── forms.py
        ├── admin.py          Asignación de roles desde el admin de Django
        ├── correos.py        Envío de códigos con Brevo
        ├── management/commands/sembrar_cuentas.py
        ├── templates/
        └── static/
```

## Roles

| Quién | Cómo entra | Qué hace |
| --- | --- | --- |
| Administrador | Cuenta creada con `createsuperuser` o marcada como staff | Ve la flota, las solicitudes y asigna roles |
| Solicitante | Rol asignado por el administrador | Crea una solicitud de transporte |
| Conductor | Rol asignado por el administrador | Acepta o rechaza el viaje y entrega el informe |
| Participante | Sin cuenta | Abre el enlace de la solicitud, confirma su correo con un código y responde una sola vez |

El administrador también puede crear una solicitud. Una solicitud puede registrar el número de pasajeros directo o generar un enlace de confirmación. La salida se pide con al menos 7 días de anticipación.

## Trabajar en local

Hace falta Python 3.12. Desde la raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd gestion_vehicular
python manage.py migrate
python manage.py sembrar_cuentas
python manage.py runserver
```

Abre http://127.0.0.1:8000/

`sembrar_cuentas` solo agrega vehículos y solicitudes de ejemplo. No crea usuarios y no elige contraseñas.

Sin `DATABASE_URL`, Django usa el archivo `gestion_vehicular/db.sqlite3`. Esa base es solo de tu computadora. No tiene las cuentas ni las solicitudes del sitio publicado.

### Archivo `.env`

Crea `gestion_vehicular/.env`. Git no lo sube. No pongas contraseñas de usuarios en ese archivo.

El arranque exige dos claves de reCAPTCHA. Cada quien las crea en https://www.google.com/recaptcha/admin con el tipo reCAPTCHA v2, casilla "No soy un robot". Google muestra una clave de sitio y una clave secreta. Esas dos van en el `.env`, no en el README:

```
RECAPTCHA_PUBLIC_KEY=la clave de sitio que te da Google
RECAPTCHA_PRIVATE_KEY=la clave secreta que te da Google
```

El correo institucional solo se envía si agregas tu clave de Brevo. Sin ella, el registro y los códigos fallan al pulsar enviar, pero el resto de pantallas funciona. La clave se obtiene en el panel de Brevo y tampoco se escribe en Git:

```
BREVO_API_KEY=tu clave de Brevo
BREVO_SENDER=Nombre del remitente <correo-verificado-en-brevo>
```

`DATABASE_URL` se deja vacía en local. No copies aquí la dirección de la base de producción.

## Sitio en Render

Render publica la rama `develop`. La base de producción es PostgreSQL en Neon, no el archivo SQLite.

En el servicio web de Render tienen que existir estas variables. Los valores se pegan en el panel de Render, no en este archivo:

| Variable | Para qué |
| --- | --- |
| `DATABASE_URL` | Cadena de conexión de Neon. Debe incluir `sslmode=require` |
| `BREVO_API_KEY` | Envío de los códigos de correo |
| `BREVO_SENDER` | Remitente verificado en Brevo |
| `RECAPTCHA_PUBLIC_KEY` | Clave de sitio de reCAPTCHA |
| `RECAPTCHA_PRIVATE_KEY` | Clave secreta de reCAPTCHA |

Al arrancar, el servicio ejecuta las migraciones y `sembrar_cuentas`. Ese comando no escribe contraseñas.

El servicio gratuito se duerme si nadie lo visita. La primera carga tarda, pero los datos siguen en Neon. La base local no se sincroniza con esa base: lo que creas en tu computadora no aparece en el sitio, ni al revés.

## Cómo colaborar

1. Clona el repositorio y trabaja sobre `develop`, o abre una rama propia a partir de ella.
2. No subas `.env`, `db.sqlite3`, contraseñas ni carpetas `__pycache__`.
3. Cuando el cambio esté listo, intégralo a `develop`. Ese es el código que vuelve a desplegar Render.

Los requisitos del sistema están en `docs/requerimientos/`.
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
