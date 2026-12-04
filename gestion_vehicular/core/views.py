import logging
import secrets
import time

from django.contrib.auth.hashers import check_password, make_password
from django.db import IntegrityError, transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse, reverse_lazy
from django.views.generic import TemplateView, CreateView, ListView, UpdateView, DetailView, DeleteView
from django.views import View
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth import logout
from django.contrib import messages
from django.forms import modelform_factory
from django.db.models import Q
from django.shortcuts import render, redirect
from django.contrib.sites.shortcuts import get_current_site
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.template.loader import render_to_string
from django.core.mail import send_mail
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from datetime import timedelta
from .models import (
    Reserva, Vehiculo, EstadoReserva, Conductor, Cuenta, EstadoOperativo,
    Notificacion, InformeViaje, IntentoRegistro, Docente, Facultad,
    ModalidadSolicitud, Participacion, EstadoParticipacion, Conductor, CodigoActivacion,
)
from .forms import (
    ReservaForm, VehiculoForm, GestionReservaForm, UnlAuthenticationForm, PerfilUsuarioForm,
    RegistroUnlForm, InformeViajeForm, CodigoRegistroForm, UnlPasswordResetForm, RecuperarContrasenaForm,
    CrearConductorForm, ActivarCuentaForm,
)
from .correos import (
    enviar_codigo_verificacion, enviar_codigo_recuperacion, notificar_registro_a_admins,
    enviar_codigo_participacion, enviar_codigo_conductor,
)

User = get_user_model()
logger = logging.getLogger(__name__)
SOLICITUD_SESION = 'solicitud_registro'
CODIGO_CUENTA_SESION = 'codigo_cuenta'
RECUPERACION_SESION = 'recuperar_clave'
INVITACION_SESION = 'invitacion_participante'
CODIGO_MINUTOS = 15
MAX_INTENTOS_CODIGO = 5
ANTICIPACION_DIAS = 7


def puede_solicitar(user):
    return (
        hasattr(user, 'docente_perfil')
        or user.rol_asignado in (User.RolesDisponibles.SOLICITANTE, User.RolesDisponibles.DOCENTE)
        or user.is_staff
        or user.is_superuser
        or hasattr(user, 'administrador_perfil')
    )


def obtener_solicitante(user, crear=False):
    if hasattr(user, 'docente_perfil'):
        return user.docente_perfil
    if not crear or not puede_solicitar(user):
        return None
    if not (user.nombres and user.apellidos and user.cedula):
        return None
    try:
        return Docente.objects.create(
            cuenta=user,
            nombres=user.nombres,
            apellidos=user.apellidos,
            cedula=user.cedula,
            facultad=user.facultad or Facultad.FEIRNNR,
            titulo='Personal UNL',
            cargo='Administrador' if (user.is_staff or hasattr(user, 'administrador_perfil')) else 'Solicitante',
        )
    except IntegrityError:
        return None


class SoloAdminMixin(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        user = request.user
        if not (user.is_staff or user.is_superuser or hasattr(user, 'administrador_perfil')):
            messages.error(request, 'Solo el administrador gestiona este módulo.')
            return redirect('dashboard_redirect')
        return super().dispatch(request, *args, **kwargs)

# --- AUTENTICACIÓN ---
class UnlLoginView(LoginView):
    template_name = 'registration/login.html'
    authentication_form = UnlAuthenticationForm
    redirect_authenticated_user = True

    def form_valid(self, form):
        if not self.request.POST.get('remember'):
            self.request.session.set_expiry(0)
        return super().form_valid(form)


@login_required
def dashboard_redirect(request):
    user = request.user

    es_admin = user.is_superuser or user.is_staff or hasattr(user, 'administrador_perfil')

    if not user.correo_verificado and not es_admin:
        return render(request, 'core/error_rol.html', {
            'titulo': 'Confirma tu correo',
            'mensaje': 'Esta cuenta todavía no demuestra que el correo institucional exista.',
            'detalle': 'Pide un código de 6 números y escríbelo aquí. Si no llega, revisa el spam o corrige el correo: puede que esa cuenta no exista.',
            'puede_verificar': True,
            'correo': user.correo,
        })

    if not es_admin and (not user.activo or user.rol_asignado == User.RolesDisponibles.NINGUNO):
        return render(request, 'core/error_rol.html', {
            'titulo': 'Solicitud en espera',
            'mensaje': 'Tu correo ya está confirmado. Falta que un administrador te asigne un rol.',
            'detalle': 'Cuando te asigne solicitante o conductor, podrás entrar a los módulos. Mientras tanto debes esperar.',
        })

    if user.rol_asignado == User.RolesDisponibles.ESTUDIANTE and not es_admin and not hasattr(user, 'docente_perfil'):
        return render(request, 'core/error_rol.html', {
            'titulo': 'Esta cuenta ya no tiene un módulo',
            'mensaje': 'Participar en un viaje ya no requiere una cuenta.',
            'detalle': 'Quien organiza el viaje te enviará un enlace. Ahí confirmas con tu correo institucional y un código, sin registrarte. Si necesitas pedir un vehículo, pide al administrador el rol de solicitante.',
        })

    if es_admin:
        return redirect('admin_dashboard')
    elif hasattr(user, 'docente_perfil'):
        return redirect('docente_home')
    elif hasattr(user, 'conductor_perfil'):
        return redirect('conductor_home')
    elif user.is_superuser or user.is_staff:
        return redirect('/admin/')
    else:
        return render(request, 'core/error_rol.html', {'mensaje': 'Usuario sin rol asignado.'})


def custom_logout(request):
    logout(request)
    return redirect('login')


# --- NOTIFICACIONES ---
@login_required
def marcar_notificacion_leida(request, pk):
    notificacion = get_object_or_404(Notificacion, pk=pk, destinatario=request.user)
    notificacion.leido = True
    notificacion.save()
    if notificacion.link: return redirect(notificacion.link)
    return redirect(request.META.get('HTTP_REFERER', '/'))

def _ip_cliente(request):
    reenviada = request.META.get('HTTP_X_FORWARDED_FOR', '')
    if reenviada:
        return reenviada.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '') or ''


def _mensaje_fallo_correo(exc):
    texto = str(exc).lower()
    if any(pista in texto for pista in (
        '550', '551', '553', 'user unknown', 'user not found', 'does not exist',
        'no such user', 'recipient address rejected', 'mailbox unavailable',
        'invalid recipient', 'recipient is invalid',
    )):
        return 'Esa cuenta de correo no existe. El mensaje no pudo entregarse; revisa el correo institucional.'
    if 'brevo_api_key' in texto or 'falta brevo_api_key' in texto:
        return 'No se envió el correo: en Render falta la variable BREVO_API_KEY.'
    if '401' in texto or 'unauthorized' in texto or 'unauthorised' in texto:
        return 'No se envió el correo: Brevo rechazó la clave API. Revisa BREVO_API_KEY en Render.'
    if 'sender' in texto or 'not yet activated' in texto:
        return 'No se envió el correo: el remitente no está verificado en Brevo. Confírmalo en Senders, domains & dedicated IPs.'
    return 'No se pudo enviar el código de verificación. Inténtalo de nuevo en unos minutos.'


def _nuevo_codigo():
    return f'{secrets.randbelow(1_000_000):06d}'


def _guardar_solicitud(request, datos, codigo):
    request.session[SOLICITUD_SESION] = {
        **datos,
        'codigo_hash': make_password(codigo),
        'expira': time.time() + CODIGO_MINUTOS * 60,
        'intentos': 0,
    }
    request.session.modified = True


def _crear_cuenta_confirmada(datos):
    user = User(
        correo=datos['correo'],
        nombres=datos['nombres'],
        apellidos=datos['apellidos'],
        cedula=datos['cedula'],
        facultad=datos['facultad'],
        carrera=datos['carrera'],
        tipo_licencia=datos.get('tipo_licencia') or '',
        correo_verificado=True,
        activo=False,
        rol_asignado=User.RolesDisponibles.NINGUNO,
    )
    user.password = datos['password']
    user.save()
    return user


def _bloqueo_de_registro(ip, correo):
    desde = timezone.now() - timedelta(hours=1)
    if ip and IntentoRegistro.objects.filter(ip=ip, creado__gte=desde).count() >= 20:
        return 'Superaste el número de intentos de registro permitidos desde esta red (20 por hora). Espera un momento e inténtalo de nuevo.'
    if correo and IntentoRegistro.objects.filter(correo__iexact=correo, creado__gte=desde).count() >= 5:
        return 'Este correo superó el número de intentos de registro permitidos (5 por hora).'
    return ''


def registrar_usuario(request):
    if request.method == 'POST':
        correo_intento = (request.POST.get('correo') or '').strip().lower()
        ip = _ip_cliente(request)
        form = RegistroUnlForm(request.POST)
        if form.is_valid():
            mensaje_bloqueo = _bloqueo_de_registro(ip, correo_intento)
            if mensaje_bloqueo:
                form.add_error(None, mensaje_bloqueo)
            else:
                IntentoRegistro.objects.filter(creado__lt=timezone.now() - timedelta(days=1)).delete()
                IntentoRegistro.objects.create(ip=ip or '0.0.0.0', correo=correo_intento[:254])
                datos = form.datos_para_confirmar()
                codigo = _nuevo_codigo()
                try:
                    enviar_codigo_verificacion(datos['correo'], datos['nombres'], codigo)
                except Exception as exc:
                    logger.exception('No se envió el código a %s', datos['correo'])
                    form.add_error('correo', _mensaje_fallo_correo(exc))
                else:
                    _guardar_solicitud(request, datos, codigo)
                    return redirect('confirmar_codigo_registro')
    else:
        form = RegistroUnlForm()
    return render(request, 'registration/registro.html', {'form': form})


def confirmar_codigo_registro(request):
    solicitud = request.session.get(SOLICITUD_SESION)
    if not solicitud:
        return redirect('registrar_usuario')

    form = CodigoRegistroForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if time.time() > solicitud.get('expira', 0):
            form.add_error('codigo', 'El código venció. Pide uno nuevo.')
        elif solicitud.get('intentos', 0) >= MAX_INTENTOS_CODIGO:
            form.add_error('codigo', 'Superaste los intentos. Pide un código nuevo.')
        elif not check_password(form.cleaned_data['codigo'], solicitud.get('codigo_hash', '')):
            solicitud['intentos'] = solicitud.get('intentos', 0) + 1
            request.session[SOLICITUD_SESION] = solicitud
            request.session.modified = True
            restantes = MAX_INTENTOS_CODIGO - solicitud['intentos']
            form.add_error('codigo', f'El código no coincide. Te quedan {max(restantes, 0)} intentos.')
        elif User.objects.filter(correo__iexact=solicitud['correo']).exists():
            form.add_error('codigo', 'Este correo ya se registró. Inicia sesión.')
        else:
            try:
                with transaction.atomic():
                    user = _crear_cuenta_confirmada(solicitud)
            except IntegrityError:
                form.add_error('codigo', 'Ese correo o esa cédula ya están registrados.')
            else:
                request.session.pop(SOLICITUD_SESION, None)
                try:
                    notificar_registro_a_admins(user, request)
                except Exception:
                    logger.exception('La cuenta %s quedó creada, pero falló el aviso al administrador', user.pk)
                return redirect('registro_en_espera')

    return render(request, 'registration/confirmar_codigo.html', {
        'form': form,
        'correo': solicitud.get('correo', ''),
    })


def reenviar_codigo_registro(request):
    if request.method != 'POST':
        return redirect('confirmar_codigo_registro')
    solicitud = request.session.get(SOLICITUD_SESION)
    if not solicitud:
        return redirect('registrar_usuario')
    codigo = _nuevo_codigo()
    try:
        enviar_codigo_verificacion(solicitud['correo'], solicitud.get('nombres') or solicitud['correo'], codigo)
    except Exception as exc:
        logger.exception('No se reenvió el código a %s', solicitud.get('correo'))
        messages.error(request, _mensaje_fallo_correo(exc))
    else:
        solicitud['codigo_hash'] = make_password(codigo)
        solicitud['expira'] = time.time() + CODIGO_MINUTOS * 60
        solicitud['intentos'] = 0
        request.session[SOLICITUD_SESION] = solicitud
        request.session.modified = True
        messages.success(request, 'Enviamos un código nuevo. El anterior ya no sirve.')
    return redirect('confirmar_codigo_registro')


def registro_en_espera(request):
    return render(request, 'registration/registro_pendiente.html')


def solicitar_recuperacion(request):
    form = UnlPasswordResetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        correo = form.cleaned_data['email']
        user = form.get_users(correo).first()
        if user is None:
            form.add_error(
                'email',
                'No hay una cuenta registrada con ese correo. Si acabas de registrarte, primero confirma el código de registro.',
            )
            return render(request, 'registration/password_reset_form.html', {'form': form})
        codigo = _nuevo_codigo()
        try:
            enviar_codigo_recuperacion(user.correo, user.nombres or user.correo, codigo)
        except Exception as exc:
            logger.exception('No se envió el código de recuperación a %s', user.correo)
            form.add_error('email', _mensaje_fallo_correo(exc))
            return render(request, 'registration/password_reset_form.html', {'form': form})
        codigo_hash = make_password(codigo)
        uid = user.pk
        request.session[RECUPERACION_SESION] = {
            'uid': uid,
            'correo': correo,
            'codigo_hash': codigo_hash,
            'expira': time.time() + CODIGO_MINUTOS * 60,
            'intentos': 0,
        }
        request.session.modified = True
        return redirect('recuperar_con_codigo')
    return render(request, 'registration/password_reset_form.html', {'form': form})


def recuperar_con_codigo(request):
    datos = request.session.get(RECUPERACION_SESION)
    if not datos:
        return redirect('password_reset')

    user = User.objects.filter(pk=datos.get('uid')).first() if datos.get('uid') else None
    usuario_form = user or User(correo=datos.get('correo') or '')
    form = RecuperarContrasenaForm(usuario_form, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        if time.time() > datos.get('expira', 0) or datos.get('intentos', 0) >= MAX_INTENTOS_CODIGO:
            form.add_error('codigo', 'El código venció o agotó los intentos. Pide uno nuevo.')
        elif user is None or not check_password(form.cleaned_data['codigo'], datos.get('codigo_hash', '')):
            datos['intentos'] = datos.get('intentos', 0) + 1
            request.session[RECUPERACION_SESION] = datos
            request.session.modified = True
            restantes = MAX_INTENTOS_CODIGO - datos['intentos']
            form.add_error('codigo', f'El código no coincide. Te quedan {max(restantes, 0)} intentos.')
        else:
            form.save()
            request.session.pop(RECUPERACION_SESION, None)
            return redirect('password_reset_complete')

    return render(request, 'registration/password_reset_codigo.html', {
        'form': form,
        'correo': datos.get('correo', ''),
    })


def reenviar_codigo_recuperacion(request):
    if request.method != 'POST':
        return redirect('recuperar_con_codigo')
    datos = request.session.get(RECUPERACION_SESION)
    if not datos:
        return redirect('password_reset')
    user = User.objects.filter(pk=datos.get('uid')).first() if datos.get('uid') else None
    codigo = _nuevo_codigo()
    if user is not None:
        try:
            enviar_codigo_recuperacion(user.correo, user.nombres or user.correo, codigo)
        except Exception as exc:
            logger.exception('No se reenvió el código de recuperación a %s', user.correo)
            messages.error(request, _mensaje_fallo_correo(exc))
            return redirect('recuperar_con_codigo')
        datos['codigo_hash'] = make_password(codigo)
    else:
        datos['codigo_hash'] = make_password(_nuevo_codigo())
    datos['expira'] = time.time() + CODIGO_MINUTOS * 60
    datos['intentos'] = 0
    request.session[RECUPERACION_SESION] = datos
    request.session.modified = True
    messages.success(request, 'Si la cuenta existe, enviamos un código nuevo. El anterior ya no sirve.')
    return redirect('recuperar_con_codigo')


@login_required
def verificar_correo_cuenta(request):
    user = request.user
    if user.correo_verificado:
        return redirect('dashboard_redirect')
    if request.method != 'POST':
        return redirect('dashboard_redirect')

    accion = request.POST.get('accion')
    if accion == 'enviar':
        codigo = _nuevo_codigo()
        try:
            enviar_codigo_verificacion(user.correo, user.nombres or user.correo, codigo)
        except Exception as exc:
            logger.exception('No se envió el código de la cuenta %s', user.pk)
            messages.error(request, _mensaje_fallo_correo(exc))
        else:
            request.session[CODIGO_CUENTA_SESION] = {
                'uid': user.pk,
                'hash': make_password(codigo),
                'expira': time.time() + CODIGO_MINUTOS * 60,
                'intentos': 0,
            }
            messages.success(request, f'Enviamos un código a {user.correo}.')
    elif accion == 'confirmar':
        datos = request.session.get(CODIGO_CUENTA_SESION) or {}
        codigo = (request.POST.get('codigo') or '').strip()
        if datos.get('uid') != user.pk:
            messages.error(request, 'Primero pide el código.')
        elif time.time() > datos.get('expira', 0) or datos.get('intentos', 0) >= MAX_INTENTOS_CODIGO:
            messages.error(request, 'Ese código venció o agotó los intentos. Pide otro.')
        elif not codigo.isdigit() or not check_password(codigo, datos.get('hash', '')):
            datos['intentos'] = datos.get('intentos', 0) + 1
            request.session[CODIGO_CUENTA_SESION] = datos
            request.session.modified = True
            messages.error(request, 'El código no coincide.')
        else:
            user.correo_verificado = True
            user.save(update_fields=['correo_verificado'])
            request.session.pop(CODIGO_CUENTA_SESION, None)
            try:
                notificar_registro_a_admins(user, request)
            except Exception:
                logger.exception('No se avisó al administrador de la cuenta %s', user.pk)
            messages.success(request, 'Correo confirmado. Ahora debes esperar a que un administrador te asigne el rol.')
    return redirect('dashboard_redirect')

def activar_cuenta(request, uidb64, token):
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(pk=uid)
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None

    if user is not None and default_token_generator.check_token(user, token):
        user.correo_verificado = True
        user.save(update_fields=['correo_verificado'])
        return render(request, 'registration/activacion_exitosa.html')
    return render(request, 'registration/activacion_fallida.html')

# --- PERFIL DE USUARIO ---
class PerfilUsuarioView(LoginRequiredMixin, UpdateView):
    template_name = 'core/perfil_form.html'
    success_url = reverse_lazy('mi_perfil')

    def dispatch(self, request, *args, **kwargs):
        user = request.user
        tiene_perfil = any(
            hasattr(user, perfil)
            for perfil in ('administrador_perfil', 'docente_perfil', 'conductor_perfil', 'estudiante_perfil')
        )
        if not tiene_perfil:
            messages.info(request, 'Tu perfil estará disponible cuando un administrador te asigne un rol.')
            return redirect('dashboard_redirect')
        return super().dispatch(request, *args, **kwargs)

    def get_object(self):
        u = self.request.user
        if hasattr(u, 'administrador_perfil'): return u.administrador_perfil
        if hasattr(u, 'docente_perfil'): return u.docente_perfil
        if hasattr(u, 'conductor_perfil'): return u.conductor_perfil
        if hasattr(u, 'estudiante_perfil'): return u.estudiante_perfil
        return None

    def get_form_class(self):
        obj = self.get_object()
        if not obj: return None
        campos = ['nombres', 'apellidos', 'cedula']
        if hasattr(obj, 'tipoLicencia'): campos.append('tipoLicencia')
        return modelform_factory(type(obj), form=PerfilUsuarioForm, fields=campos)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['rol_usuario'] = self.request.user.rol_nombre
        ctx['email_usuario'] = self.request.user.correo
        return ctx

    def form_valid(self, form):
        messages.success(self.request, "Perfil actualizado correctamente.")
        return super().form_valid(form)


# --- DOCENTE ---
@login_required
def docente_home(request):
    if not hasattr(request.user, 'docente_perfil'): return redirect('login')
    context = {'user_name': request.user.docente_perfil.getNombreCompleto(),
               'facultad': request.user.docente_perfil.get_facultad_display()}
    return render(request, 'core/docente_home.html', context)


class SolicitarReservaView(LoginRequiredMixin, CreateView):
    model = Reserva
    form_class = ReservaForm
    template_name = 'core/solicitud_form.html'

    def dispatch(self, request, *args, **kwargs):
        if not puede_solicitar(request.user):
            messages.error(request, 'Solo un solicitante o un administrador puede pedir un vehículo.')
            return redirect('dashboard_redirect')
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return reverse('docente_reserva_detalle', args=[self.object.pk])

    def form_valid(self, form):
        perfil = obtener_solicitante(self.request.user, crear=True)
        if perfil is None:
            form.add_error(None, 'Para solicitar transporte la cuenta necesita nombres, apellidos y cédula.')
            return self.form_invalid(form)
        form.instance.solicitante = perfil
        if form.cleaned_data.get('modalidad') == ModalidadSolicitud.INVITACION:
            horas = form.cleaned_data.get('horas_vigencia') or 24
            form.instance.invitacion_expira = timezone.now() + timedelta(hours=horas)
        else:
            form.instance.invitacion_expira = None

        inicio = form.cleaned_data['fechaInicio']
        fin = form.cleaned_data['fechaFin']
        aforo = form.cleaned_data['aforo']

        ocupados = Reserva.objects.filter(
            Q(estado='ACEPTADA') | Q(estado='ESPERA_CONDUCTOR'),
            fechaInicio__lt=fin,
            fechaFin__gt=inicio
        ).values_list('vehiculo_id', flat=True)

        vehiculo_optimo = Vehiculo.objects.filter(
            disponibilidad=True, estado='ACTIVO', aforo__gte=aforo
        ).exclude(id__in=ocupados).first()

        if vehiculo_optimo:
            form.instance.vehiculo = vehiculo_optimo
            if vehiculo_optimo.conductor:
                form.instance.conductor = vehiculo_optimo.conductor
                form.instance.estado = EstadoReserva.ESPERA_CONDUCTOR
                messages.success(self.request, f"Vehículo asignado: {vehiculo_optimo.placa}.")
            else:
                form.instance.estado = EstadoReserva.ESPERA_ADMIN
                messages.warning(self.request, "Vehículo sin conductor asignado. Pendiente de Admin.")
        else:
            form.instance.estado = EstadoReserva.ESPERA_ADMIN
            messages.warning(self.request, "Sin vehículo disponible en ese horario. Enviado a lista de espera.")

        response = super().form_valid(form)
        if self.object.modalidad == ModalidadSolicitud.INVITACION:
            messages.success(self.request, 'Solicitud creada. Copia el enlace y compártelo con quienes van a viajar.')
        return response


class MisReservasListView(LoginRequiredMixin, ListView):
    model = Reserva
    template_name = 'core/lista_reservas.html'
    context_object_name = 'reservas'

    def get_queryset(self):
        perfil = obtener_solicitante(self.request.user)
        if perfil:
            return Reserva.objects.filter(solicitante=perfil).order_by('-fechaInicio')
        return Reserva.objects.none()


class DocenteReservaDetailView(LoginRequiredMixin, DetailView):
    model = Reserva
    template_name = 'core/docente_reserva_detail.html'
    context_object_name = 'reserva'

    def get_queryset(self):
        perfil = obtener_solicitante(self.request.user)
        if perfil:
            return Reserva.objects.filter(solicitante=perfil)
        if self.request.user.is_staff or self.request.user.is_superuser or hasattr(self.request.user, 'administrador_perfil'):
            return Reserva.objects.all()
        return Reserva.objects.none()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        reserva = self.object
        ctx['confirmados_count'] = reserva.pasajeros_confirmados()
        ctx['participaciones'] = reserva.participaciones.all()
        ctx['rechazados_count'] = reserva.participaciones.filter(estado=EstadoParticipacion.RECHAZADO).count()
        if reserva.modalidad == ModalidadSolicitud.INVITACION and reserva.token_invitacion:
            ctx['enlace_invitacion'] = self.request.build_absolute_uri(
                reverse('invitacion_publica', args=[reserva.token_invitacion])
            )
        return ctx


class CancelarReservaDocenteView(LoginRequiredMixin, View):
    def post(self, request, pk):
        perfil = obtener_solicitante(request.user)
        if perfil is None:
            messages.error(request, 'No tienes solicitudes para anular.')
            return redirect('dashboard_redirect')
        reserva = get_object_or_404(Reserva, pk=pk, solicitante=perfil)
        estados_permitidos = [EstadoReserva.ESPERA_ADMIN, EstadoReserva.ESPERA_CONDUCTOR]

        if reserva.fechaInicio - timezone.now() < timedelta(days=ANTICIPACION_DIAS):
            messages.error(request, 'Solo puedes anular una solicitud con al menos 7 días de anticipación.')
        elif reserva.estado in estados_permitidos:
            reserva.estado = EstadoReserva.ANULADA
            reserva.save()
            messages.success(request, 'Anulaste la solicitud.')
        else:
            messages.error(request, 'Esta solicitud ya fue procesada y no se puede anular.')

        return redirect('lista_reservas')


# --- CONDUCTOR ---
@login_required
def conductor_home(request):
    if not hasattr(request.user, 'conductor_perfil'): return redirect('login')
    conductor = request.user.conductor_perfil

    if request.method == 'POST':
        reserva_id = request.POST.get('reserva_id')
        accion = request.POST.get('accion')
        try:
            reserva = Reserva.objects.get(id=reserva_id, conductor=conductor)
            if accion == 'aceptar':
                reserva.estado = EstadoReserva.ACEPTADA
                reserva.save()
                messages.success(request, "Viaje aceptado.")
            elif accion == 'rechazar':
                reserva.estado = EstadoReserva.CHOFER_RECHAZO
                reserva.save()
                messages.info(request, "Viaje rechazado.")
        except Reserva.DoesNotExist:
            pass

    ctx = {
        'user_name': conductor.getNombreCompleto(),
        'pendientes': Reserva.objects.filter(conductor=conductor, estado=EstadoReserva.ESPERA_CONDUCTOR),
        'confirmados': Reserva.objects.filter(conductor=conductor).filter(
            Q(estado=EstadoReserva.ACEPTADA) | Q(estado=EstadoReserva.FINALIZADA))
    }
    return render(request, 'core/conductor_home.html', ctx)


class ConductorReservaDetailView(LoginRequiredMixin, DetailView):
    model = Reserva
    template_name = 'core/conductor_reserva_detail.html'
    context_object_name = 'reserva'

    def get_queryset(self):
        if hasattr(self.request.user, 'conductor_perfil'): return Reserva.objects.filter(
            conductor=self.request.user.conductor_perfil)
        return Reserva.objects.none()


class CrearInformeViajeView(LoginRequiredMixin, CreateView):
    model = InformeViaje
    form_class = InformeViajeForm
    template_name = 'core/informe_viaje_form.html'
    success_url = reverse_lazy('conductor_home')

    def form_valid(self, form):
        reserva = get_object_or_404(Reserva, pk=self.kwargs['pk'])
        form.instance.reserva = reserva
        response = super().form_valid(form)

        reserva.estado = EstadoReserva.FINALIZADA
        reserva.save()
        messages.success(self.request, "Informe enviado y viaje finalizado.")
        return response


# --- ADMIN ---
@login_required
def admin_dashboard(request):
    if not (hasattr(request.user, 'administrador_perfil') or request.user.is_superuser or request.user.is_staff):
        return redirect('login')
    nombre = request.user.administrador_perfil.getNombreCompleto() if hasattr(request.user,
                                                                              'administrador_perfil') else 'SuperAdmin'
    context = {
        'user_name': nombre,
        'vehiculos_activos': Vehiculo.objects.filter(estado=EstadoOperativo.ACTIVO).count(),
        'reservas_pendientes': Reserva.objects.filter(estado=EstadoReserva.ESPERA_ADMIN).count(),
        'usuarios_totales': Cuenta.objects.count(),
        'en_mantenimiento': Vehiculo.objects.filter(estado=EstadoOperativo.EN_MANTENIMIENTO).count(),
        'sin_conductor': Vehiculo.objects.filter(conductor__isnull=True, estado=EstadoOperativo.ACTIVO).count(),
        'puede_solicitar': puede_solicitar(request.user),
    }
    return render(request, 'core/admin_dashboard.html', context)


class AdminReservasListView(SoloAdminMixin, ListView):
    model = Reserva
    template_name = 'core/admin_reservas_list.html'
    context_object_name = 'reservas'

    def get_queryset(self): return Reserva.objects.exclude(estado=EstadoReserva.ANULADA).order_by('-fechaInicio')


class AdminReservaDetailView(SoloAdminMixin, DetailView):
    model = Reserva
    template_name = 'core/admin_reserva_detail.html'
    context_object_name = 'reserva'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        try:
            context['informe'] = self.object.informe
        except InformeViaje.DoesNotExist:
            context['informe'] = None
        return context


class GestionarReservaView(SoloAdminMixin, UpdateView):
    model = Reserva
    form_class = GestionReservaForm
    template_name = 'core/gestion_reserva_form.html'
    success_url = reverse_lazy('admin_reservas')

    def form_valid(self, form):
        messages.success(self.request, "Reserva actualizada.")
        return super().form_valid(form)


class EliminarReservaView(SoloAdminMixin, DeleteView):
    model = Reserva
    template_name = 'core/reserva_confirm_delete.html'
    success_url = reverse_lazy('admin_reservas')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, "Reserva eliminada.")
        return super().delete(request, *args, **kwargs)


class AdminVehiculosListView(SoloAdminMixin, ListView):
    model = Vehiculo
    template_name = 'core/admin_vehiculos_list.html'
    context_object_name = 'vehiculos'

    def get_queryset(self):
        vehiculos = Vehiculo.objects.select_related('conductor', 'universidad').order_by('placa')
        estado = self.request.GET.get('estado') or ''
        texto = (self.request.GET.get('q') or '').strip()
        if estado:
            vehiculos = vehiculos.filter(estado=estado)
        if texto:
            vehiculos = vehiculos.filter(Q(placa__icontains=texto) | Q(modelo__icontains=texto))
        return vehiculos

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = (self.request.GET.get('q') or '').strip()
        ctx['estado'] = self.request.GET.get('estado') or ''
        ctx['estados'] = EstadoOperativo.choices
        ctx['activos'] = Vehiculo.objects.filter(estado=EstadoOperativo.ACTIVO).count()
        ctx['mantenimiento'] = Vehiculo.objects.filter(estado=EstadoOperativo.EN_MANTENIMIENTO).count()
        ctx['sin_conductor'] = Vehiculo.objects.filter(conductor__isnull=True).count()
        return ctx


class CrearVehiculoView(SoloAdminMixin, CreateView):
    model = Vehiculo
    form_class = VehiculoForm
    template_name = 'core/vehiculo_form.html'
    success_url = reverse_lazy('admin_vehiculos')

    def form_valid(self, form):
        messages.success(self.request, "Vehículo registrado.")
        return super().form_valid(form)


class EditarVehiculoView(SoloAdminMixin, UpdateView):
    model = Vehiculo
    form_class = VehiculoForm
    template_name = 'core/vehiculo_form.html'
    success_url = reverse_lazy('admin_vehiculos')

    def form_valid(self, form):
        messages.success(self.request, "Vehículo actualizado.")
        return super().form_valid(form)


class EliminarVehiculoView(SoloAdminMixin, DeleteView):
    model = Vehiculo
    template_name = 'core/vehiculo_confirm_delete.html'
    success_url = reverse_lazy('admin_vehiculos')

    def delete(self, request, *args, **kwargs):
        messages.success(self.request, "Vehículo eliminado.")
        return super().delete(request, *args, **kwargs)


@login_required
def crear_conductor(request):
    if not (request.user.is_staff or request.user.is_superuser or hasattr(request.user, 'administrador_perfil')):
        messages.error(request, 'Solo el administrador puede crear conductores.')
        return redirect('dashboard_redirect')
    form = CrearConductorForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        datos = form.cleaned_data
        codigo = _nuevo_codigo()
        try:
            with transaction.atomic():
                cuenta = User.objects.create(
                    correo=datos['correo'],
                    nombres=datos['nombres'],
                    apellidos=datos['apellidos'],
                    cedula=datos['cedula'],
                    tipo_licencia=datos['tipo_licencia'],
                    rol_asignado=User.RolesDisponibles.CONDUCTOR,
                    activo=True,
                    correo_verificado=True,
                )
                cuenta.set_unusable_password()
                cuenta.save(update_fields=['password'])
                Conductor.objects.create(
                    cuenta=cuenta,
                    nombres=datos['nombres'],
                    apellidos=datos['apellidos'],
                    cedula=datos['cedula'],
                    tipoLicencia=datos['tipo_licencia'],
                    disponibilidad=True,
                )
                CodigoActivacion.objects.update_or_create(
                    cuenta=cuenta,
                    defaults={
                        'codigo_hash': make_password(codigo),
                        'expira': timezone.now() + timedelta(hours=24),
                        'intentos': 0,
                    },
                )
                enviar_codigo_conductor(cuenta.correo, cuenta.nombres, codigo)
        except Exception as exc:
            logger.exception('No se pudo crear el conductor %s', datos['correo'])
            messages.error(request, _mensaje_fallo_correo(exc))
        else:
            messages.success(request, f'Se creó la cuenta y se envió el código a {datos["correo"]}.')
            return redirect('admin_usuarios')
    return render(request, 'core/crear_conductor.html', {'form': form})


def activar_cuenta_con_codigo(request):
    form = ActivarCuentaForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        correo = (form.cleaned_data.get('correo') or '').strip().lower()
        cuenta = User.objects.filter(correo__iexact=correo).first()
        codigo = CodigoActivacion.objects.filter(cuenta=cuenta).first() if cuenta else None
        if codigo is None or timezone.now() > codigo.expira:
            form.add_error('codigo', 'Ese código no está vigente. Pide al administrador que lo envíe de nuevo.')
        elif codigo.intentos >= MAX_INTENTOS_CODIGO:
            form.add_error('codigo', 'Se agotaron los intentos. Pide un código nuevo.')
        elif not check_password(form.cleaned_data['codigo'], codigo.codigo_hash):
            codigo.intentos += 1
            codigo.save(update_fields=['intentos'])
            form.add_error('codigo', 'El código no coincide.')
        else:
            form.user = cuenta
            form.save()
            codigo.delete()
            messages.success(request, 'Contraseña lista. Ya puedes iniciar sesión.')
            return redirect('login')
    return render(request, 'registration/activar_cuenta_codigo.html', {'form': form})


class AdminUsuariosListView(SoloAdminMixin, ListView):
    model = Cuenta
    template_name = 'core/admin_usuarios_list.html'
    context_object_name = 'usuarios'

    def get_queryset(self): return Cuenta.objects.all().order_by('-date_joined')


@login_required
def estudiante_home(request):
    messages.info(request, 'Participar en un viaje se hace con el enlace que envía el solicitante, sin una cuenta.')
    return redirect('dashboard_redirect')


def invitacion_publica(request, token):
    reserva = get_object_or_404(Reserva, token_invitacion=token)
    if reserva.modalidad != ModalidadSolicitud.INVITACION:
        return render(request, 'core/invitacion.html', {'cerrada': True, 'reserva': reserva, 'motivo_cierre': 'Esta solicitud no usa enlace de confirmación.'})
    if not reserva.invitacion_vigente:
        return render(request, 'core/invitacion.html', {'cerrada': True, 'reserva': reserva, 'motivo_cierre': 'El plazo para confirmar ya terminó.'})

    sesion = request.session.get(INVITACION_SESION) or {}
    misma = sesion.get('token') == str(reserva.token_invitacion)
    correo = (sesion.get('correo') or '') if misma else ''
    verificado = bool(misma and sesion.get('verificado') and correo)
    respuesta = Participacion.objects.filter(reserva=reserva, correo=correo).first() if correo else None
    form = CodigoRegistroForm() if correo and not verificado else None

    if request.method == 'POST':
        accion = request.POST.get('accion')
        if accion == 'correo':
            correo_nuevo = (request.POST.get('correo') or '').strip().lower()
            if not correo_nuevo.endswith('@unl.edu.ec'):
                messages.error(request, 'Usa un correo institucional @unl.edu.ec.')
            elif Participacion.objects.filter(reserva=reserva, correo=correo_nuevo).exists():
                messages.info(request, 'Ese correo ya respondió a esta salida. La respuesta no se puede cambiar.')
            else:
                codigo = _nuevo_codigo()
                try:
                    enviar_codigo_participacion(correo_nuevo, codigo, reserva.motivo)
                except Exception as exc:
                    messages.error(request, _mensaje_fallo_correo(exc))
                else:
                    request.session[INVITACION_SESION] = {
                        'token': str(reserva.token_invitacion),
                        'correo': correo_nuevo,
                        'codigo_hash': make_password(codigo),
                        'expira': (timezone.now() + timedelta(minutes=CODIGO_MINUTOS)).isoformat(),
                        'intentos': 0,
                        'verificado': False,
                    }
                    messages.success(request, f'Enviamos un código a {correo_nuevo}. Escríbelo aquí, sin abrir enlaces del correo.')
            return redirect('invitacion_publica', token=token)

        if accion == 'codigo' and misma and not verificado:
            form = CodigoRegistroForm(request.POST)
            expira = parse_datetime(sesion.get('expira') or '') or timezone.now()
            if timezone.is_naive(expira):
                expira = timezone.make_aware(expira)
            if timezone.now() > expira:
                messages.error(request, 'El código venció. Pide uno nuevo.')
            elif sesion.get('intentos', 0) >= MAX_INTENTOS_CODIGO:
                messages.error(request, 'Demasiados intentos. Pide un código nuevo.')
            elif form.is_valid() and check_password(form.cleaned_data['codigo'], sesion.get('codigo_hash', '')):
                sesion['verificado'] = True
                request.session[INVITACION_SESION] = sesion
                messages.success(request, 'Correo confirmado. Ahora indica si viajas.')
            else:
                sesion['intentos'] = sesion.get('intentos', 0) + 1
                request.session[INVITACION_SESION] = sesion
                messages.error(request, 'El código no coincide.')
            return redirect('invitacion_publica', token=token)

        if accion in ('confirmar', 'rechazar') and verificado and respuesta is None:
            try:
                Participacion.objects.create(
                    reserva=reserva,
                    correo=correo,
                    nombres=(request.POST.get('nombres') or '').strip(),
                    apellidos=(request.POST.get('apellidos') or '').strip(),
                    estado=EstadoParticipacion.CONFIRMADO if accion == 'confirmar' else EstadoParticipacion.RECHAZADO,
                )
            except IntegrityError:
                messages.info(request, 'Ese correo ya respondió a esta salida.')
            else:
                messages.success(request, 'Guardamos tu respuesta. No hace falta crear una cuenta.')
            return redirect('invitacion_publica', token=token)

    return render(request, 'core/invitacion.html', {
        'reserva': reserva,
        'correo': correo,
        'verificado': verificado,
        'respuesta': respuesta,
        'form_codigo': form,
        'cupo': reserva.pasajeros_confirmados(),
    })


class HomeView(TemplateView): template_name = 'core/home.html'