# UniBus

Sistema de gestión de transporte de la Universidad Nacional de Loja. Un solicitante pide un vehículo, el administrador gestiona la flota y el conductor confirma el viaje. Quien va a viajar no crea una cuenta: responde por un enlace.

Sitio publicado: https://gestion-transporte-unl.onrender.com

La rama que Render despliega es `develop`.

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
| Administrador | Cuenta con acceso de staff | Ve la flota, las solicitudes y asigna roles |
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

Sin `DATABASE_URL`, Django usa el archivo `gestion_vehicular/db.sqlite3`. Esa base es solo de tu computadora. No tiene las cuentas ni las solicitudes del sitio publicado.

### Archivo `.env`

Crea `gestion_vehicular/.env`. Git no lo sube. El arranque exige las dos claves de reCAPTCHA. Para probar en local sirven las claves de prueba de Google:

```
RECAPTCHA_PUBLIC_KEY=6LeIxAcTAAAAAJcZVRqyHh71UMIEGNQ_MXjiZKhI
RECAPTCHA_PRIVATE_KEY=6LeIxAcTAAAAAGG-vFI1TnRWxMZNFuojJ4WifJWe
```

El correo institucional solo se envía si agregas la clave de Brevo. Sin ella, el registro y los códigos fallan al pulsar enviar, pero el resto de pantallas funciona.

```
BREVO_API_KEY=
BREVO_SENDER=Gestión de Transporte UNL <jorge.luzuriaga@unl.edu.ec>
```

`DATABASE_URL` se deja vacía en local. No copies aquí la dirección de Neon.

### Cuentas

Cada persona crea la suya. No se guardan contraseñas en el repositorio, en el README ni en el código.

La primera cuenta de administrador se crea en local. El comando pregunta el correo y la contraseña, y solo quedan en tu base:

```powershell
python manage.py createsuperuser
```

Usa un correo `@unl.edu.ec` y una contraseña propia, de al menos 8 caracteres, que no sea una palabra común ni solo números.

Los demás compañeros entran a http://127.0.0.1:8000/registrarse/ y se registran con su correo institucional. Después, el administrador abre http://127.0.0.1:8000/admin/ y les asigna **Solicitante** o **Conductor**. Hasta ese momento pueden iniciar sesión, pero ven una pantalla de espera.

`python manage.py sembrar_cuentas` solo agrega vehículos y solicitudes de ejemplo (`UNL-1001`, `UNL-2040`, `UNL-3312` y `UNL-0188`). No elige contraseñas.

## Sitio en Render

Render publica la rama `develop`. La base de producción es PostgreSQL en Neon, no el archivo SQLite.

En el servicio web de Render tienen que existir estas variables:

| Variable | Para qué |
| --- | --- |
| `DATABASE_URL` | Cadena de conexión de Neon. Debe incluir `sslmode=require` |
| `BREVO_API_KEY` | Envío de los códigos de correo |
| `BREVO_SENDER` | Remitente verificado en Brevo |
| `RECAPTCHA_PUBLIC_KEY` | Clave pública real de reCAPTCHA |
| `RECAPTCHA_PRIVATE_KEY` | Clave secreta real de reCAPTCHA |

Al arrancar, el servicio ejecuta las migraciones y `sembrar_cuentas`. Ese comando no escribe contraseñas. Si hace falta definir la del administrador que ya existe, crea en Render la variable privada `CLAVE_ADMIN`, vuelve a desplegar y después bórrala del panel. No la pongas en Git.

El servicio gratuito se duerme si nadie lo visita. La primera carga tarda, pero los datos siguen en Neon. La base local no se sincroniza con esa base: lo que creas en tu computadora no aparece en el sitio, ni al revés.

## Cómo colaborar

1. Clona el repositorio y trabaja sobre `develop`, o abre una rama propia a partir de ella.
2. No subas `.env`, `db.sqlite3` ni carpetas `__pycache__`.
3. Cuando el cambio esté listo, intégralo a `develop`. Ese es el código que vuelve a desplegar Render.

Los requisitos del sistema están en `docs/requerimientos/`.
