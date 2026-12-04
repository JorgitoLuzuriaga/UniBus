import uuid

from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone

# --- MANAGER DE USUARIO ---
class CuentaManager(BaseUserManager):
    def create_user(self, correo, password=None, **extra_fields):
        if not correo:
            raise ValueError('El usuario debe tener un correo electrónico')
        correo = self.normalize_email(correo)
        user = self.model(correo=correo, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, correo, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        return self.create_user(correo, password, **extra_fields)


# --- ENUMERACIONES ---
class TipoVehiculo(models.TextChoices):
    CAMIONETA = 'CAMIONETA', 'Camioneta'
    BUS = 'BUS', 'Bus'
    BUSETA = 'BUSETA', 'Buseta'
    CARRO = 'CARRO', 'Carro'


class EstadoReserva(models.TextChoices):
    ANULADA = 'ANULADA', 'Anulada'
    ESPERA_CONDUCTOR = 'ESPERA_CONDUCTOR', 'Esperando Confirmación de Conductor'
    CHOFER_RECHAZO = 'CHOFER_RECHAZO', 'Conductor Rechazó (Reasignar)'
    ESPERA_ADMIN = 'ESPERA_ADMIN', 'Esperando Aprobación Admin'
    ACEPTADA = 'ACEPTADA', 'Aceptada y Programada'
    RECHAZADA = 'RECHAZADA', 'Rechazada Definitivamente'
    FINALIZADA = 'FINALIZADA', 'Viaje Finalizado (Informe Entregado)'

class Facultad(models.TextChoices):
    FARNR = 'FARNR', 'Facultad Agropecuaria y de Recursos Naturales Renovables'
    FEAC = 'FEAC', 'Facultad de la Educación, el Arte y la Comunicación'
    FEIRNNR = 'FEIRNNR', 'Facultad de la Energía, las Industrias y los Recursos Naturales no Renovables'
    FJSA = 'FJSA', 'Facultad Jurídica, Social y Administrativa'
    FSALUD = 'FSALUD', 'Facultad de la Salud Humana'
    UEDL = 'UEDL', 'Unidad de Educación a Distancia y en Línea'
    RNR = 'RNR', 'Recursos No Renovables y Energía (registro anterior)'


CARRERAS_POR_FACULTAD = {
    Facultad.FARNR: [
        ('AGRONOMIA', 'Agronomía'),
        ('ING_AGRICOLA', 'Ingeniería Agrícola'),
        ('ING_AMBIENTAL', 'Ingeniería Ambiental'),
        ('ING_FORESTAL', 'Ingeniería Forestal'),
        ('MEDICINA_VETERINARIA', 'Medicina Veterinaria'),
    ],
    Facultad.FEAC: [
        ('ARTES_MUSICALES', 'Artes Musicales'),
        ('ARTES_VISUALES', 'Artes Visuales'),
        ('COMUNICACION', 'Comunicación'),
        ('EDUCACION_BASICA', 'Educación Básica'),
        ('EDUCACION_ESPECIAL', 'Educación Especial'),
        ('EDUCACION_INICIAL', 'Educación Inicial'),
        ('PEDAGOGIA_FISICA', 'Pedagogía de la Actividad Física'),
        ('PEDAGOGIA_LENGUA', 'Pedagogía de la Lengua y la Literatura'),
        ('PEDAGOGIA_CIENCIAS', 'Pedagogía de las Ciencias Experimentales'),
        ('PEDAGOGIA_IDIOMAS', 'Pedagogía de los Idiomas'),
        ('PSICOPEDAGOGIA', 'Psicopedagogía'),
    ],
    Facultad.FEIRNNR: [
        ('ARQUITECTURA_SOSTENIBLE', 'Arquitectura Sostenible'),
        ('COMPUTACION', 'Computación'),
        ('ELECTRICIDAD', 'Electricidad'),
        ('ELECTROMECANICA', 'Electromecánica'),
        ('AUTOMOTRIZ', 'Automotriz'),
        ('INGENIERIA_CIVIL', 'Ingeniería Civil'),
        ('MINAS', 'Minas'),
        ('TELECOMUNICACIONES', 'Telecomunicaciones'),
        ('GEOLOGIA', 'Geología'),
    ],
    Facultad.FJSA: [
        ('ADMIN_EMPRESAS', 'Administración de Empresas'),
        ('ADMIN_PUBLICA', 'Administración Pública'),
        ('CONTABILIDAD', 'Contabilidad y Auditoría'),
        ('DERECHO', 'Derecho'),
        ('ECONOMIA', 'Economía'),
        ('FINANZAS', 'Finanzas'),
        ('TRABAJO_SOCIAL', 'Trabajo Social'),
        ('TURISMO', 'Turismo'),
    ],
    Facultad.FSALUD: [
        ('ENFERMERIA', 'Enfermería'),
        ('LABORATORIO_CLINICO', 'Laboratorio Clínico'),
        ('MEDICINA', 'Medicina'),
        ('ODONTOLOGIA', 'Odontología'),
        ('PSICOLOGIA_CLINICA', 'Psicología Clínica'),
    ],
    Facultad.UEDL: [
        ('ADMIN_EMPRESAS_DIST', 'Administración de Empresas (a distancia)'),
        ('AGRONEGOCIOS_DIST', 'Agronegocios (a distancia)'),
        ('COMUNICACION_DIST', 'Comunicación (a distancia)'),
        ('CONTABILIDAD_DIST', 'Contabilidad y Auditoría (a distancia)'),
        ('DERECHO_DIST', 'Derecho (a distancia)'),
        ('EDUCACION_BASICA_DIST', 'Educación Básica (a distancia)'),
        ('EDUCACION_INICIAL_DIST', 'Educación Inicial (a distancia)'),
        ('PEDAGOGIA_INFO_DIST', 'Pedagogía de la Información (a distancia)'),
    ],
}

_carreras_unicas = []
_codigos_carrera = set()
CARRERA_A_FACULTAD = {}
for _facultad, _carreras in CARRERAS_POR_FACULTAD.items():
    for _codigo, _nombre in _carreras:
        CARRERA_A_FACULTAD[_codigo] = _facultad
        if _codigo not in _codigos_carrera:
            _codigos_carrera.add(_codigo)
            _carreras_unicas.append((_codigo, _nombre))

# El valor guardado tiene que ser el código (COMPUTACION), no el nombre visible.
# TextChoices('Nombre', [('CODIGO', 'Nombre')]) interpreta el nombre como valor.
Carrera = models.TextChoices(
    'Carrera',
    {codigo: (codigo, nombre) for codigo, nombre in _carreras_unicas},
)


class EstadoAsistencia(models.TextChoices):
    SIN_RESPUESTA = 'SIN_RESPUESTA', 'Sin Respuesta'
    CONFIRMADO = 'CONFIRMADO', 'Confirmado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'


class ModalidadSolicitud(models.TextChoices):
    DIRECTA = 'DIRECTA', 'Cantidad directa de pasajeros'
    INVITACION = 'INVITACION', 'Enlace de confirmación'


class EstadoParticipacion(models.TextChoices):
    CONFIRMADO = 'CONFIRMADO', 'Confirmado'
    RECHAZADO = 'RECHAZADO', 'Rechazado'


# Nuevos Enums para Gestión de Flota
class EstadoOperativo(models.TextChoices):
    ACTIVO = 'ACTIVO', 'Activo'
    EN_MANTENIMIENTO = 'MANTENIMIENTO', 'En Mantenimiento'
    FUERA_SERVICIO = 'FUERA_SERVICIO', 'Fuera de Servicio'


class CondicionVehiculo(models.TextChoices):
    EXCELENTE = 'EXCELENTE', 'Excelente'
    BUENA = 'BUENA', 'Buena'
    REGULAR = 'REGULAR', 'Regular'
    MALA = 'MALA', 'Mala'


# --- MODELOS PRINCIPALES ---
class Universidad(models.Model):
    nombre = models.CharField(max_length=100)
    direccion = models.CharField(max_length=200)
    telefono = models.CharField(max_length=20)

    def __str__(self):
        return self.nombre


class Cuenta(AbstractBaseUser, PermissionsMixin):
    correo = models.EmailField(unique=True, verbose_name='Correo Electrónico')
    activo = models.BooleanField(default=False) # Empieza inactivo hasta que lo apruebes
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    # NUEVOS CAMPOS: Para guardar los datos del registro antes de tener un rol
    nombres = models.CharField(max_length=100, blank=True, null=True)
    apellidos = models.CharField(max_length=100, blank=True, null=True)
    cedula = models.CharField(max_length=20, unique=True, blank=True, null=True)
    facultad = models.CharField(max_length=20, choices=Facultad.choices, blank=True, default='')
    carrera = models.CharField(max_length=80, choices=Carrera.choices, blank=True, default='')
    tipo_licencia = models.CharField(max_length=5, blank=True, default='')
    # Las cuentas ya existentes quedan como verificadas. El registro nuevo lo pone en False.
    correo_verificado = models.BooleanField(default=True)
    
    # Selector de Rol para el Administrador
    class RolesDisponibles(models.TextChoices):
        NINGUNO = 'NINGUNO', 'Pendiente de Asignación'
        SOLICITANTE = 'SOLICITANTE', 'Solicitante'
        CONDUCTOR = 'CONDUCTOR', 'Conductor'
        # Valores antiguos: siguen válidos en cuentas ya guardadas.
        DOCENTE = 'DOCENTE', 'Solicitante (registro anterior)'
        ESTUDIANTE = 'ESTUDIANTE', 'Cuenta antigua de participante'

    rol_asignado = models.CharField(
        max_length=20, 
        choices=RolesDisponibles.choices, 
        default=RolesDisponibles.NINGUNO
    )

    objects = CuentaManager()
    USERNAME_FIELD = 'correo'
    REQUIRED_FIELDS = []

    @property
    def is_active(self):
        # Django rechaza el login si este atributo no existe.
        # La aprobación del rol sigue en `activo` y se revisa después de entrar.
        return True

    def get_rol_perfil(self):
        roles = self.RolesDisponibles
        if self.rol_asignado in (roles.SOLICITANTE, roles.DOCENTE) and hasattr(self, 'docente_perfil'):
            return 'Solicitante', self.docente_perfil
        if hasattr(self, 'administrador_perfil') or self.is_staff or self.is_superuser:
            return 'Administrador', getattr(self, 'administrador_perfil', None)
        if self.rol_asignado == roles.CONDUCTOR and hasattr(self, 'conductor_perfil'):
            return 'Conductor', self.conductor_perfil
        if self.rol_asignado == roles.ESTUDIANTE and hasattr(self, 'estudiante_perfil'):
            return 'Cuenta antigua', self.estudiante_perfil
        if not self.activo or self.rol_asignado == roles.NINGUNO:
            return 'Pendiente de aprobación', None
        return 'Sin perfil', None

    @property
    def es_solicitante(self):
        return self.rol_asignado in (
            self.RolesDisponibles.SOLICITANTE,
            self.RolesDisponibles.DOCENTE,
        ) and hasattr(self, 'docente_perfil')

    @property
    def rol_nombre(self):
        return self.get_rol_perfil()[0]

    @property
    def nombre_completo(self):
        if self.nombres and self.apellidos:
            return f"{self.nombres} {self.apellidos}"
        return self.correo



class Persona(models.Model):
    nombres = models.CharField(max_length=100)
    apellidos = models.CharField(max_length=100)
    cedula = models.CharField(max_length=50, unique=True)
    cuenta = models.OneToOneField(Cuenta, on_delete=models.CASCADE, related_name='%(class)s_perfil')

    class Meta:
        abstract = True

    def getNombreCompleto(self):
        return f"{self.nombres} {self.apellidos}"

    def __str__(self):
        return self.getNombreCompleto()


# --- HERENCIA DE PERFILES ---
class Administrador(Persona):
    fechaInicio = models.DateField()
    fechaFin = models.DateField(null=True, blank=True)


class Conductor(Persona):
    tipoLicencia = models.CharField(max_length=20)
    disponibilidad = models.BooleanField(default=True)


class Docente(Persona):
    """Perfil permanente de quien pide un vehículo. En pantalla se llama solicitante."""
    facultad = models.CharField(max_length=50, choices=Facultad.choices)
    titulo = models.CharField(max_length=100)
    cargo = models.CharField(max_length=80, blank=True, default='')

    class Meta:
        verbose_name = 'Solicitante'
        verbose_name_plural = 'Solicitantes'


class Estudiante(Persona):
    facultad = models.CharField(max_length=50, choices=Facultad.choices)
    carrera = models.CharField(max_length=50, choices=Carrera.choices, default=Carrera.COMPUTACION)


# --- MODELOS DE NEGOCIO ---
class Vehiculo(models.Model):
    placa = models.CharField(max_length=20, unique=True)
    modelo = models.CharField(max_length=50)
    tipoVehiculo = models.CharField(max_length=20, choices=TipoVehiculo.choices)
    aforo = models.IntegerField()
    universidad = models.ForeignKey(Universidad, on_delete=models.CASCADE, related_name='vehiculos')

    # Conductor asignado por defecto
    conductor = models.ForeignKey(Conductor, on_delete=models.SET_NULL, null=True, blank=True, related_name='vehiculos')

    # Estado y Condición (Gestión de Flota)
    estado = models.CharField(max_length=20, choices=EstadoOperativo.choices, default=EstadoOperativo.ACTIVO)
    condicion = models.CharField(max_length=20, choices=CondicionVehiculo.choices, default=CondicionVehiculo.BUENA)

    # Disponibilidad simple para filtros rápidos
    disponibilidad = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.tipoVehiculo} - {self.placa} ({self.get_estado_display()})"


class Reserva(models.Model):
    # ... (MANTENER CAMPOS EXISTENTES DE RESERVA) ...
    motivo = models.TextField()
    aforo = models.IntegerField()
    fechaInicio = models.DateTimeField()
    fechaFin = models.DateTimeField()
    destino_canton = models.CharField(max_length=100)
    destino_parroquia = models.CharField(max_length=100)
    destino_calle_principal = models.CharField(max_length=200)
    destino_calle_secundaria = models.CharField(max_length=200)

    estado = models.CharField(max_length=20, choices=EstadoReserva.choices, default=EstadoReserva.ESPERA_CONDUCTOR)
    solicitante = models.ForeignKey(Docente, on_delete=models.CASCADE, related_name='reservas_solicitadas')
    vehiculo = models.ForeignKey(Vehiculo, on_delete=models.SET_NULL, null=True, blank=True, related_name='reservas')
    conductor = models.ForeignKey(Conductor, on_delete=models.SET_NULL, null=True, blank=True, related_name='reservas_asignadas')
    modalidad = models.CharField(
        max_length=20,
        choices=ModalidadSolicitud.choices,
        default=ModalidadSolicitud.DIRECTA,
    )
    origen = models.CharField(max_length=200, blank=True, default='')
    solicitante_participa = models.BooleanField(default=True)
    token_invitacion = models.UUIDField(null=True, blank=True, unique=True, editable=False)
    invitacion_expira = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.token_invitacion:
            self.token_invitacion = uuid.uuid4()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Reserva {self.id} - {self.destino_canton}"

    @property
    def invitacion_vigente(self):
        if self.modalidad != ModalidadSolicitud.INVITACION or not self.invitacion_expira:
            return False
        if self.estado in (EstadoReserva.ANULADA, EstadoReserva.RECHAZADA, EstadoReserva.FINALIZADA):
            return False
        return timezone.now() <= self.invitacion_expira

    def pasajeros_confirmados(self):
        if self.modalidad == ModalidadSolicitud.DIRECTA:
            return self.aforo
        confirmados = self.participaciones.filter(estado=EstadoParticipacion.CONFIRMADO)
        total = confirmados.count()
        if self.solicitante_participa:
            correo = (self.solicitante.cuenta.correo or '').lower()
            if correo and not confirmados.filter(correo__iexact=correo).exists():
                total += 1
        return total

# --- NUEVO MODELO: INFORME DE VIAJE ---
class InformeViaje(models.Model):
    reserva = models.OneToOneField(Reserva, on_delete=models.CASCADE, related_name='informe')
    kilometraje_final = models.PositiveIntegerField(help_text="Kilometraje al terminar el viaje")
    nivel_combustible = models.CharField(max_length=50, choices=[
        ('LLENO', 'Lleno'), ('3/4', '3/4'), ('1/2', '1/2'), ('1/4', '1/4'), ('RESERVA', 'Reserva')
    ])
    novedades = models.TextField(blank=True, null=True, help_text="Incidentes o comentarios del viaje")
    fecha_registro = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Informe Reserva #{self.reserva.id}"

class Notificacion(models.Model):
    destinatario = models.ForeignKey(Cuenta, on_delete=models.CASCADE, related_name='notificaciones')
    mensaje = models.CharField(max_length=255)
    leido = models.BooleanField(default=False)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    link = models.CharField(max_length=200, blank=True, null=True)

    class Meta:
        ordering = ['-fecha_creacion']

    def __str__(self):
        return f"Para {self.destinatario}: {self.mensaje}"


class Participacion(models.Model):
    """Respuesta de una persona invitada. No crea una cuenta permanente."""
    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE, related_name='participaciones')
    correo = models.EmailField()
    nombres = models.CharField(max_length=100, blank=True, default='')
    apellidos = models.CharField(max_length=100, blank=True, default='')
    estado = models.CharField(max_length=20, choices=EstadoParticipacion.choices)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['reserva', 'correo'], name='participacion_unica_por_correo'),
        ]
        ordering = ['-fecha_registro']

    def save(self, *args, **kwargs):
        self.correo = (self.correo or '').strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.correo} en reserva {self.reserva_id}'

    @property
    def nombre_visible(self):
        completo = f'{self.nombres} {self.apellidos}'.strip()
        return completo or self.correo


class Asistencia(models.Model):
    estado = models.CharField(max_length=20, choices=EstadoAsistencia.choices, default=EstadoAsistencia.SIN_RESPUESTA)
    fechaRegistro = models.DateTimeField(auto_now_add=True)
    reserva = models.ForeignKey(Reserva, on_delete=models.CASCADE, related_name='asistencias')
    estudiante = models.ForeignKey(Estudiante, on_delete=models.CASCADE, related_name='asistencias')

    class Meta:
        unique_together = ('reserva', 'estudiante')


class CodigoActivacion(models.Model):
    """Código para que un conductor elegido por el administrador cree su contraseña."""
    cuenta = models.OneToOneField(Cuenta, on_delete=models.CASCADE, related_name='codigo_activacion')
    codigo_hash = models.CharField(max_length=128)
    expira = models.DateTimeField()
    intentos = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f'Código de {self.cuenta.correo}'


class IntentoRegistro(models.Model):
    ip = models.CharField(max_length=45)
    correo = models.EmailField(blank=True)
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['ip', 'creado']),
            models.Index(fields=['correo', 'creado']),
        ]