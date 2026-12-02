"""
WSGI config for gestion_vehicular project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/6.0/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'gestion_vehicular.settings')

application = get_wsgi_application()

# En Render la base es Neon. Al arrancar se crean las tablas y las cuentas de prueba.
if os.environ.get('DATABASE_URL', '').strip():
    import logging

    from django.core.management import call_command

    _registro = logging.getLogger(__name__)
    try:
        call_command('migrate', interactive=False, verbosity=1)
        call_command('sembrar_cuentas')
    except Exception:
        _registro.exception('No se pudo preparar la base de Neon al arrancar.')
