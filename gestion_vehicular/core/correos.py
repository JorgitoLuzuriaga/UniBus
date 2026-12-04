import logging

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.db.models import Q
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from anymail.message import AnymailMessage
from decouple import config

from .models import Cuenta, Notificacion

logger = logging.getLogger(__name__)


def _enviar(asunto, cuerpo_html, destinatarios, cuerpo_texto=None):
    if not getattr(settings, 'ANYMAIL', {}).get('BREVO_API_KEY'):
        raise RuntimeError('Falta BREVO_API_KEY en las variables de entorno de Render.')

    mensaje = AnymailMessage(
        subject=asunto,
        body=cuerpo_texto or 'Abre este mensaje en un correo que pueda mostrar HTML.',
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=destinatarios,
    )
    mensaje.attach_alternative(cuerpo_html, 'text/html')
    try:
        mensaje.send()
    except Exception:
        logger.exception(
            'Brevo rechazó el correo "%s" hacia %s desde %s',
            asunto,
            ', '.join(destinatarios),
            settings.DEFAULT_FROM_EMAIL,
        )
        raise


def _texto_codigo(nombre, codigo, minutos, motivo):
    return (
        f'Hola {nombre},\n\n'
        f'{motivo}\n\n'
        f'Tu código es: {codigo}\n\n'
        f'Escríbelo en el sitio web. No abras enlaces. Vence en {minutos} minutos.\n'
    )


def enviar_codigo_recuperacion(correo, nombre, codigo):
    nombre = nombre or correo
    html = render_to_string('registration/codigo_recuperacion_email.html', {
        'nombre': nombre,
        'codigo': codigo,
        'minutos': 15,
    })
    _enviar(
        'Código para restablecer tu contraseña - Gestión de Transporte UNL',
        html,
        [correo],
        _texto_codigo(nombre, codigo, 15, 'Usa este código para elegir una nueva contraseña.'),
    )


def enviar_codigo_verificacion(correo, nombre, codigo):
    nombre = nombre or correo
    html = render_to_string('registration/codigo_verificacion_email.html', {
        'nombre': nombre,
        'codigo': codigo,
        'minutos': 15,
    })
    _enviar(
        'Código de verificación - Gestión de Transporte UNL',
        html,
        [correo],
        _texto_codigo(nombre, codigo, 15, 'Usa este código para confirmar tu registro.'),
    )


def enviar_codigo_conductor(correo, nombre, codigo):
    nombre = nombre or correo
    html = render_to_string('registration/codigo_conductor_email.html', {
        'nombre': nombre,
        'codigo': codigo,
        'horas': 24,
    })
    _enviar(
        'Tu cuenta de conductor - Gestión de Transporte UNL',
        html,
        [correo],
        (
            f'Hola {nombre},\n\n'
            'El administrador creó tu cuenta de conductor.\n'
            'Entra al sitio escribiéndolo en el navegador. No abras enlaces.\n'
            'En la pantalla de ingreso elige «Tengo un código para elegir mi contraseña».\n\n'
            f'Tu código es: {codigo}\n\n'
            'Vence en 24 horas.\n'
        ),
    )


def enviar_codigo_participacion(correo, codigo, actividad):
    html = render_to_string('registration/codigo_participacion_email.html', {
        'codigo': codigo,
        'minutos': 15,
        'actividad': actividad,
    })
    _enviar(
        'Código para confirmar tu participación - Gestión de Transporte UNL',
        html,
        [correo],
        _texto_codigo(correo, codigo, 15, f'Usa este código para responder si participas en: {actividad}.'),
    )


def enviar_confirmacion_registro(user, request):
    """Compatibilidad con enlaces de activación ya enviados."""
    protocolo = 'https' if request.is_secure() else 'http'
    contexto = {
        'user': user,
        'domain': request.get_host(),
        'uid': urlsafe_base64_encode(force_bytes(user.pk)),
        'token': default_token_generator.make_token(user),
        'protocol': protocolo,
    }
    html = render_to_string('registration/activacion_email.html', contexto)
    _enviar('Confirma tu correo - Gestión de Transporte UNL', html, [user.correo])


def notificar_registro_a_admins(user, request):
    admins = Cuenta.objects.filter(
        Q(is_staff=True) | Q(administrador_perfil__isnull=False)
    ).distinct()
    correos = {admin.correo for admin in admins if admin.correo}
    extra = config('ADMIN_EMAIL', default='').strip()
    if extra:
        correos.add(extra)
    if not correos:
        correos.add('jorge.luzuriaga@unl.edu.ec')
    correos.discard(user.correo)

    try:
        enlace = request.build_absolute_uri(
            reverse('admin:core_cuenta_change', args=[user.pk])
        )
    except Exception:
        logger.exception('No se pudo armar el enlace de revisión del registro %s', user.pk)
        enlace = ''

    contexto = {
        'user': user,
        'enlace': enlace,
        'facultad': user.get_facultad_display() or 'No indicada',
        'carrera': user.get_carrera_display() or 'No indicada',
        'licencia': f'Tipo {user.tipo_licencia}' if user.tipo_licencia else 'No aplica',
    }
    if correos:
        try:
            html = render_to_string('registration/admin_nuevo_registro_email.html', contexto)
            _enviar(
                f'Nuevo registro pendiente: {user.nombre_completo}',
                html,
                sorted(correos),
            )
        except Exception:
            logger.exception('No se pudo avisar por correo del registro %s', user.pk)

    for admin in admins:
        try:
            Notificacion.objects.create(
                destinatario=admin,
                mensaje=f'Nuevo registro de {user.nombre_completo} ({user.correo}). Asigna el rol.',
                link=enlace or reverse('admin:core_cuenta_change', args=[user.pk]),
            )
        except Exception:
            logger.exception('No se pudo notificar en el sistema el registro %s', user.pk)
