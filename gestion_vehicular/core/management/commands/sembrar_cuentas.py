import os
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import IntegrityError, transaction
from django.utils import timezone

from core.models import (
    Administrador, Conductor, Cuenta, Docente, EstadoOperativo, EstadoParticipacion,
    EstadoReserva, Facultad, InformeViaje, ModalidadSolicitud, Participacion, Reserva,
    Universidad, Vehiculo,
)


class Command(BaseCommand):
    help = 'Crea el administrador y un conductor de prueba si todavía no existen.'

    def handle(self, *args, **options):
        self._asegurar_admin()
        self._asegurar_conductor()
        self._asegurar_flota_y_viajes()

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
            self._clave_desde_entorno(cuenta, 'CLAVE_ADMIN')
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
            self._clave_desde_entorno(cuenta, 'CLAVE_CONDUCTOR')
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

    def _clave_desde_entorno(self, cuenta, variable):
        """Solo usa una contraseña si está en el entorno del servidor, nunca en el código."""
        clave = os.environ.get(variable, '').strip()
        if clave:
            cuenta.set_password(clave)
            return

    def _asegurar_flota_y_viajes(self):
        universidad, _ = Universidad.objects.get_or_create(
            nombre='Universidad Nacional de Loja',
            defaults={
                'direccion': 'Av. Pío Jaramillo Alvarado, Loja',
                'telefono': '072547252',
            },
        )
        conductor = Cuenta.objects.get(correo='conductor.prueba@unl.edu.ec').conductor_perfil
        solicitante = self._solicitante_demo()
        ahora = timezone.now().replace(minute=0, second=0, microsecond=0)

        bus = self._vehiculo(
            'UNL-1001', 'Hino 2022', 'BUS', 40, universidad, conductor,
            EstadoOperativo.ACTIVO, 'EXCELENTE', True,
        )
        buseta = self._vehiculo(
            'UNL-2040', 'Hyundai County', 'BUSETA', 24, universidad, conductor,
            EstadoOperativo.ACTIVO, 'BUENA', True,
        )
        self._vehiculo(
            'UNL-3312', 'Chevrolet D-Max', 'CAMIONETA', 4, universidad, None,
            EstadoOperativo.EN_MANTENIMIENTO, 'REGULAR', False,
        )
        self._vehiculo(
            'UNL-0188', 'Kia Soluto', 'CARRO', 5, universidad, None,
            EstadoOperativo.FUERA_SERVICIO, 'MALA', False,
        )

        salida = ahora + timedelta(days=12)
        self._reserva(
            'Salida de campo a Catamayo',
            solicitante, bus, conductor, EstadoReserva.ACEPTADA,
            ModalidadSolicitud.DIRECTA, 28, salida, salida + timedelta(hours=8),
            'Catamayo', 'San José', 'Av. Isidro Ayora', 'Calle Sucre',
            'Campus UNL', True, None,
        )
        espera = ahora + timedelta(days=15)
        self._reserva(
            'Visita técnica a Vilcabamba',
            solicitante, buseta, conductor, EstadoReserva.ESPERA_CONDUCTOR,
            ModalidadSolicitud.DIRECTA, 18, espera, espera + timedelta(hours=6),
            'Loja', 'Vilcabamba', 'Av. Eterna Juventud', 'Calle Diego Vaca',
            'Campus UNL', True, None,
        )
        admin = ahora + timedelta(days=20)
        self._reserva(
            'Gira académica a Zaruma',
            solicitante, None, None, EstadoReserva.ESPERA_ADMIN,
            ModalidadSolicitud.DIRECTA, 35, admin, admin + timedelta(days=1),
            'Zaruma', 'Zaruma', 'Calle El Oro', 'Calle Sucre',
            'Campus UNL', True, None,
        )
        invitacion = ahora + timedelta(days=18)
        viaje_enlace = self._reserva(
            'Práctica de campo en Malacatos',
            solicitante, bus, conductor, EstadoReserva.ACEPTADA,
            ModalidadSolicitud.INVITACION, 30, invitacion, invitacion + timedelta(hours=7),
            'Loja', 'Malacatos', 'Vía a Malacatos', 'Entrada al valle',
            'Campus UNL', True, ahora + timedelta(hours=48),
        )
        if viaje_enlace:
            Participacion.objects.get_or_create(
                reserva=viaje_enlace, correo='ana.perez@unl.edu.ec',
                defaults={'nombres': 'Ana', 'apellidos': 'Pérez', 'estado': EstadoParticipacion.CONFIRMADO},
            )
            Participacion.objects.get_or_create(
                reserva=viaje_enlace, correo='luis.mora@unl.edu.ec',
                defaults={'nombres': 'Luis', 'apellidos': 'Mora', 'estado': EstadoParticipacion.RECHAZADO},
            )

        pasado = ahora - timedelta(days=3)
        cerrado = self._reserva(
            'Traslado interno al centro de Loja',
            solicitante, buseta, conductor, EstadoReserva.FINALIZADA,
            ModalidadSolicitud.DIRECTA, 12, pasado, pasado + timedelta(hours=3),
            'Loja', 'Sagrario', 'Calle Bolívar', 'Calle Rocafuerte',
            'Campus UNL', False, None,
        )
        if cerrado and not hasattr(cerrado, 'informe'):
            InformeViaje.objects.create(
                reserva=cerrado,
                kilometraje_final=128450,
                nivel_combustible='3/4',
                novedades='Viaje sin novedades.',
            )
        self.stdout.write('Flota y solicitudes de ejemplo listas.')

    def _solicitante_demo(self):
        cuenta = Cuenta.objects.get(correo='admin@unl.edu.ec')
        if hasattr(cuenta, 'docente_perfil'):
            return cuenta.docente_perfil
        return Docente.objects.create(
            cuenta=cuenta,
            nombres=cuenta.nombres or 'Admin',
            apellidos=cuenta.apellidos or 'UNL',
            cedula='0100000005',
            facultad=Facultad.FEIRNNR,
            titulo='Personal UNL',
            cargo='Administrador',
        )

    def _vehiculo(self, placa, modelo, tipo, aforo, universidad, conductor, estado, condicion, disponible):
        vehiculo, _ = Vehiculo.objects.get_or_create(
            placa=placa,
            defaults={
                'modelo': modelo,
                'tipoVehiculo': tipo,
                'aforo': aforo,
                'universidad': universidad,
                'conductor': conductor,
                'estado': estado,
                'condicion': condicion,
                'disponibilidad': disponible,
            },
        )
        return vehiculo

    def _reserva(self, motivo, solicitante, vehiculo, conductor, estado, modalidad, aforo, inicio, fin, canton, parroquia, calle1, calle2, origen, participa, expira):
        reserva = Reserva.objects.filter(motivo=motivo, solicitante=solicitante).first()
        if reserva:
            return reserva
        return Reserva.objects.create(
            motivo=motivo,
            aforo=aforo,
            fechaInicio=inicio,
            fechaFin=fin,
            destino_canton=canton,
            destino_parroquia=parroquia,
            destino_calle_principal=calle1,
            destino_calle_secundaria=calle2,
            estado=estado,
            solicitante=solicitante,
            vehiculo=vehiculo,
            conductor=conductor,
            modalidad=modalidad,
            origen=origen,
            solicitante_participa=participa,
            invitacion_expira=expira,
        )
