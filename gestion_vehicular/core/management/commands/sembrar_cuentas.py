from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import Administrador, Conductor, Cuenta


class Command(BaseCommand):
    help = 'Crea el administrador y un conductor de prueba si todavía no existen.'

    def handle(self, *args, **options):
        self._asegurar_admin()
        self._asegurar_conductor()

    def _asegurar_admin(self):
        correo = 'admin@unl.edu.ec'
        with transaction.atomic():
            cuenta, _creada = Cuenta.objects.get_or_create(
                correo=correo,
                defaults={
                    'nombres': 'Admin',
                    'apellidos': 'UNL',
                    'cedula': '0100000001',
                    'activo': True,
                    'correo_verificado': True,
                    'is_staff': True,
                    'is_superuser': True,
                    'rol_asignado': Cuenta.RolesDisponibles.NINGUNO,
                },
            )
            cuenta.nombres = cuenta.nombres or 'Admin'
            cuenta.apellidos = cuenta.apellidos or 'UNL'
            cuenta.cedula = cuenta.cedula or '0100000001'
            cuenta.activo = True
            cuenta.correo_verificado = True
            cuenta.is_staff = True
            cuenta.is_superuser = True
            cuenta.save()
            if not hasattr(cuenta, 'administrador_perfil'):
                try:
                    Administrador.objects.create(
                        cuenta=cuenta,
                        nombres=cuenta.nombres,
                        apellidos=cuenta.apellidos,
                        cedula='0100000002',
                        fechaInicio=timezone.now().date(),
                    )
                except IntegrityError:
                    self.stdout.write('El perfil de administrador ya estaba ocupado por otra cédula.')
        self.stdout.write(f'Administrador listo: {correo}')

    def _asegurar_conductor(self):
        correo = 'conductor.prueba@unl.edu.ec'
        with transaction.atomic():
            cuenta, _creada = Cuenta.objects.get_or_create(
                correo=correo,
                defaults={
                    'nombres': 'Carlos',
                    'apellidos': 'Prueba',
                    'cedula': '0100000003',
                    'activo': True,
                    'correo_verificado': True,
                    'is_staff': False,
                    'is_superuser': False,
                    'rol_asignado': Cuenta.RolesDisponibles.CONDUCTOR,
                    'tipo_licencia': 'D',
                },
            )
            cuenta.nombres = cuenta.nombres or 'Carlos'
            cuenta.apellidos = cuenta.apellidos or 'Prueba'
            cuenta.cedula = cuenta.cedula or '0100000003'
            cuenta.activo = True
            cuenta.correo_verificado = True
            cuenta.is_staff = False
            cuenta.is_superuser = False
            cuenta.rol_asignado = Cuenta.RolesDisponibles.CONDUCTOR
            cuenta.tipo_licencia = cuenta.tipo_licencia or 'D'
            cuenta.save()
            if not hasattr(cuenta, 'conductor_perfil'):
                Conductor.objects.create(
                    cuenta=cuenta,
                    nombres=cuenta.nombres,
                    apellidos=cuenta.apellidos,
                    cedula='0100000004',
                    tipoLicencia='D',
                    disponibilidad=True,
                )
        self.stdout.write(f'Conductor listo: {correo}')
