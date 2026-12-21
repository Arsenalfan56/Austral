# logistica/models.py
from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User
from django.core.validators import RegexValidator
import qrcode
from io import BytesIO
from django.core.files import File
import random

# ==========================================
# MODELOS ORIGINALES (Equipos, QR, Perfil)
# ==========================================
class Equipo(models.Model):
    OPCIONES_EQUIPO = [
        ('bently_nevada', 'Sistemas Bently Nevada'),
        ('ccc', 'Sistemas de Control Compressor Controls Corporation (CCC)'),
        ('compresor_aire', 'Compresor de aire'),
        ('transportador_faja', 'Transportador de faja'),
        ('bomba_centrifuga', 'Bomba centrífuga'),
        ('transformador_potencia', 'Transformador de potencia'),
        ('interruptor_potencia', 'Interruptor de potencia'),
        ('tablero_electrico', 'Tablero eléctrico'),
        ('puesta_tierra', 'Sistema de puesta a tierra'),
        ('banco_bateria', 'Banco de batería'),
        ('rectificadores', 'Rectificadores'),
        ('sistema_das', 'Sistema DAS (Pararrayos)'),
        ('analizador_fire_gas', 'Analizador Fire & Gas'),
        ('transmisor_radar', 'Transmisor tipo radar'),
        ('sis', 'Sistema Instrumentado de Seguridad (SIS)'),
    ]

    OPCIONES_CLIENTE = [
        ('pdvsa', 'PDVSA'),
        ('pequiven', 'Pequiven'),
        ('sinovensa', 'Sinovensa'),
        ('petrocedeno', 'Petrocedeño'),
        ('petromonagas', 'Petromonagas'),
        ('petropiar', 'Petropiar'),
        ('otros', 'Otros'),
    ]

    nombre = models.CharField(max_length=100, choices=OPCIONES_EQUIPO, verbose_name="Nombre del Equipo")

    codigo_serial = models.CharField(
        max_length=5,
        unique=True,
        verbose_name="Código Serial (Equipo Base)",
        validators=[
            RegexValidator(
                regex=r'^\d{5}$',
                message='El código serial debe contener exactamente 5 números.',
                code='invalid_serial'
            )
        ]
    )

    cliente = models.CharField(max_length=100, choices=OPCIONES_CLIENTE, default='pdvsa', verbose_name="Cliente")
    estado = models.CharField(max_length=50, default='Activo', verbose_name="Estado")
    qr_code = models.ImageField(upload_to='qrcodes/', blank=True, null=True, verbose_name="Código QR")
    foto_equipo = models.ImageField(upload_to='equipos/', blank=True, null=True, verbose_name="Foto del Equipo")

    def save(self, *args, **kwargs):
        if not self.qr_code and self.codigo_serial:
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(f'Equipo: {self.get_nombre_display()} | Cliente: {self.get_cliente_display()} | Serial: {self.codigo_serial}')
            qr.make(fit=True)
            img = qr.make_image(fill_color="black", back_color="white")
            buffer = BytesIO()
            img.save(buffer, format="PNG")
            filename = f'qr_{self.codigo_serial}.png'
            self.qr_code.save(filename, File(buffer), save=False)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_nombre_display()} - {self.codigo_serial}"

    class Meta:
        verbose_name = "Equipo"
        verbose_name_plural = "Equipos"


class PerfilUsuario(models.Model):
    ROL_CHOICES = [
        ('ADMIN', 'Administrador'),
        ('INGENIERO', 'Ingeniero'),
        ('TECNICO', 'Técnico'),
    ]

    ESTADO_SOLICITUD_CHOICES = [
        ('PENDIENTE', 'Pendiente de aprobación'),
        ('APROBADO', 'Aprobado'),
        ('RECHAZADO', 'Rechazado'),
        ('DESACTIVADO', 'Desactivado'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    rol = models.CharField(max_length=20, choices=ROL_CHOICES, default='TECNICO', verbose_name="Rol")

    # NUEVO: control del flujo de aprobación
    estado_solicitud = models.CharField(
        max_length=20,
        choices=ESTADO_SOLICITUD_CHOICES,
        default='APROBADO',
        verbose_name="Estado de la solicitud"
    )
    fecha_solicitud = models.DateTimeField(
        default=timezone.now,
        verbose_name="Fecha de solicitud"
    )

    foto = models.ImageField(upload_to='perfiles/', blank=True, null=True)
    telefono = models.CharField(max_length=20, blank=True, null=True, verbose_name="Teléfono")
    nombre_completo = models.CharField(max_length=150, blank=True, null=True, verbose_name="Nombre completo")

    def __str__(self):
        return f"{self.user.username} ({self.get_rol_display()})"

    class Meta:
        verbose_name = "Perfil de Usuario"
        verbose_name_plural = "Perfiles de Usuarios"


# ==========================================
# MODELOS DE ÓRDENES
# ==========================================

class RegistroCalibracion(models.Model):
    OPCIONES_EQUIPO_CALIBRACION = [
        ('transmisor_presion', 'Transmisor de presión'),
        ('transmisor_caudal', 'Transmisor de caudal (flujo)'),
        ('transmisor_nivel', 'Transmisor de nivel'),
        ('transmisor_temperatura', 'Transmisor de temperatura'),
        ('analizador_fire_gas', 'Analizador de Fire & Gas'),
        ('transmisor_radar', 'Transmisor tipo radar (medición de nivel)'),
        ('valvula_seguridad', 'Válvula de seguridad'),
        ('valvula_control', 'Válvula de control'),
        ('sis', 'Sistema Instrumentado de Seguridad (SIS)'),
    ]

    OPCIONES_CLIENTE_CALIBRACION = [
        ('pdvsa', 'PDVSA'),
        ('pequiven', 'Pequiven'),
        ('sinovensa', 'Sinovensa'),
        ('petrocedeno', 'Petrocedeño'),
        ('petromonagas', 'Petromonagas'),
        ('petropiar', 'Petropiar'),
        ('otros', 'Otros'),
    ]

    equipo = models.CharField(max_length=100, choices=OPCIONES_EQUIPO_CALIBRACION, verbose_name="Equipo", default='transmisor_presion')
    codigo_orden = models.CharField(max_length=5, unique=True, editable=False, blank=True, null=True, verbose_name="Código de Orden")
    cliente = models.CharField(max_length=100, choices=OPCIONES_CLIENTE_CALIBRACION, verbose_name="Cliente", default='pdvsa')
    tiene_precision = models.BooleanField(default=False, verbose_name="¿Tiene precisión?")
    tiene_confiabilidad = models.BooleanField(default=False, verbose_name="¿Tiene confiabilidad?")
    cumple_estandares = models.BooleanField(default=False, verbose_name="¿Cumple estándares?")
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Registro")
    es_efectiva = models.BooleanField(default=False, editable=False)

    def save(self, *args, **kwargs):
        if not self.codigo_orden:
            nuevo_codigo = str(random.randint(10000, 99999))
            while RegistroCalibracion.objects.filter(codigo_orden=nuevo_codigo).exists():
                nuevo_codigo = str(random.randint(10000, 99999))
            self.codigo_orden = nuevo_codigo

        if self.tiene_precision and self.tiene_confiabilidad and self.cumple_estandares:
            self.es_efectiva = True
        else:
            self.es_efectiva = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_equipo_display()} - {self.get_cliente_display()} - Orden: {self.codigo_orden or 'N/A'}"

    class Meta:
        verbose_name = "Registro de Calibración"
        verbose_name_plural = "Registro de Calibraciones"


class OrdenVibracion(models.Model):
    OPCIONES_EQUIPO_VIBRACION = [
        ('bently_nevada', 'Sistemas Bently Nevada'),
        ('ccc', 'Sistemas de Control Compressor Controls Corporation (CCC)'),
        ('compresor_aire', 'Compresor de aire'),
        ('transportador_faja', 'Transportador de faja'),
        ('bomba_centrifuga', 'Bomba centrífuga'),
        ('motor_electrico', 'Motor eléctrico'),
        ('turbina', 'Turbina'),
        ('ventilador_extractor', 'Ventilador / Extractor'),
        ('valvula_control', 'Válvula de control'),
    ]

    OPCIONES_CLIENTE_VIBRACION = [
        ('pdvsa', 'PDVSA'),
        ('pequiven', 'Pequiven'),
        ('sinovensa', 'Sinovensa'),
        ('petrocedeno', 'Petrocedeño'),
        ('petromonagas', 'Petromonagas'),
        ('petropiar', 'Petropiar'),
        ('otros', 'Otros'),
    ]

    equipo = models.CharField(max_length=100, choices=OPCIONES_EQUIPO_VIBRACION, verbose_name="Equipo", default='bently_nevada')
    codigo_orden = models.CharField(max_length=5, unique=True, editable=False, blank=True, null=True, verbose_name="Código de Orden")
    cliente = models.CharField(max_length=100, choices=OPCIONES_CLIENTE_VIBRACION, verbose_name="Cliente", default='pdvsa')
    diagnostico_completo = models.BooleanField(default=False, verbose_name="¿El diagnóstico está completo?")
    cumple_estandares = models.BooleanField(default=False, verbose_name="¿Cumple con los estándares establecidos?")
    registro_estructurado = models.BooleanField(default=False, verbose_name="¿El técnico realizó un registro estructurado del servicio?")
    fecha_registro = models.DateTimeField(auto_now_add=True, verbose_name="Fecha de Registro")
    es_efectiva = models.BooleanField(default=False, editable=False, verbose_name="¿Orden Efectiva?")

    def save(self, *args, **kwargs):
        if not self.codigo_orden:
            nuevo_codigo = str(random.randint(10000, 99999))
            while OrdenVibracion.objects.filter(codigo_orden=nuevo_codigo).exists():
                nuevo_codigo = str(random.randint(10000, 99999))
            self.codigo_orden = nuevo_codigo

        if self.diagnostico_completo and self.cumple_estandares and self.registro_estructurado:
            self.es_efectiva = True
        else:
            self.es_efectiva = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_equipo_display()} - {self.get_cliente_display()} - Orden: {self.codigo_orden or 'N/A'}"

    class Meta:
        verbose_name = "Orden de Vibración"
        verbose_name_plural = "Órdenes de Vibración"


class DiagnosticoPredictivo(models.Model):
    OPCIONES_CLIENTE = [
        ('pdvsa', 'PDVSA'),
        ('pequiven', 'Pequiven'),
        ('sinovensa', 'Sinovensa'),
        ('petrocedeno', 'Petrocedeño'),
        ('petromonagas', 'Petromonagas'),
        ('petropiar', 'Petropiar'),
        ('otros', 'Otros'),
    ]

    OPCIONES_SERVICIO = [
        ('calibracion', 'Servicio de Calibración'),
        ('vibracion', 'Orden de Vibración'),
    ]

    codigo_orden = models.CharField(max_length=5, unique=True, blank=True, null=True, verbose_name="Código de Orden")

    equipo = models.CharField(max_length=150, verbose_name="Equipo")
    cliente = models.CharField(max_length=100, choices=OPCIONES_CLIENTE, verbose_name="Cliente", default='pdvsa')
    servicio = models.CharField(max_length=20, choices=OPCIONES_SERVICIO, verbose_name="Servicio", default='calibracion')
    fecha_inicio = models.DateTimeField(verbose_name="Fecha y Hora de Inicio")
    fecha_fin = models.DateTimeField(verbose_name="Fecha y Hora de Fin")
    tiempo_total_minutos = models.FloatField(default=0, editable=False, verbose_name="Tiempo total (Minutos)")

    def save(self, *args, **kwargs):
        if not self.codigo_orden:
            nuevo_codigo = str(random.randint(10000, 99999))
            while DiagnosticoPredictivo.objects.filter(codigo_orden=nuevo_codigo).exists():
                nuevo_codigo = str(random.randint(10000, 99999))
            self.codigo_orden = nuevo_codigo

        if self.fecha_inicio and self.fecha_fin:
            diferencia = self.fecha_fin - self.fecha_inicio
            self.tiempo_total_minutos = round(diferencia.total_seconds() / 60, 2)
        else:
            self.tiempo_total_minutos = 0
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Diagnóstico {self.codigo_orden} - {self.equipo}"

    class Meta:
        verbose_name = "Diagnóstico Predictivo"
        verbose_name_plural = "Diagnósticos Predictivos"


class RegistroInforme(models.Model):
    OPCIONES_CLIENTE = [
        ('pdvsa', 'PDVSA'),
        ('pequiven', 'Pequiven'),
        ('sinovensa', 'Sinovensa'),
        ('petrocedeno', 'Petrocedeño'),
        ('petromonagas', 'Petromonagas'),
        ('petropiar', 'Petropiar'),
        ('otros', 'Otros'),
    ]

    OPCIONES_SERVICIO = [
        ('calibracion', 'Servicio de Calibración'),
        ('vibracion', 'Orden de Vibración'),
    ]

    codigo_orden = models.CharField(max_length=5, unique=True, blank=True, null=True, verbose_name="Código de Orden")

    titulo = models.CharField(max_length=200, verbose_name="Título del informe", editable=False, blank=True)
    equipo = models.CharField(max_length=150, verbose_name="Equipo", blank=True)
    cliente = models.CharField(max_length=100, choices=OPCIONES_CLIENTE, verbose_name="Cliente", default='pdvsa')
    servicio = models.CharField(max_length=20, choices=OPCIONES_SERVICIO, verbose_name="Servicio", default='calibracion')
    diagnostico_previo = models.ForeignKey(DiagnosticoPredictivo, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Diagnóstico Previo")
    hora_inicio = models.DateTimeField(default=timezone.now, verbose_name="Hora de inicio")
    hora_fin = models.DateTimeField(verbose_name="Hora de fin")
    tiempo_generacion_horas = models.FloatField(default=0, editable=False, verbose_name="Tiempo de generación (h)")

    def save(self, *args, **kwargs):
        if not self.codigo_orden:
            nuevo_codigo = str(random.randint(10000, 99999))
            while RegistroInforme.objects.filter(codigo_orden=nuevo_codigo).exists():
                nuevo_codigo = str(random.randint(10000, 99999))
            self.codigo_orden = nuevo_codigo

        if self.servicio and self.equipo and self.cliente:
            nombre_servicio = self.get_servicio_display()
            nombre_cliente = self.get_cliente_display()
            self.titulo = f"Informe de {nombre_servicio} a {self.equipo} de {nombre_cliente}"

        if self.hora_fin:
            diferencia = self.hora_fin - self.hora_inicio
            self.tiempo_generacion_horas = round(diferencia.total_seconds() / 3600, 2)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"Informe {self.codigo_orden} - {self.titulo}"

    class Meta:
        verbose_name = "Registro de Informe"
        verbose_name_plural = "Registros de Informes"


# ==========================================
# NUEVOS MODELOS: CHECKLISTS DINÁMICOS
# ==========================================

class ItemChecklist(models.Model):
    TIPO_CHOICES = [
        ('vibracion', 'Orden de Vibración'),
        ('calibracion', 'Registro de Calibración'),
    ]

    tipo = models.CharField(max_length=20, choices=TIPO_CHOICES, verbose_name="Tipo de checklist")
    texto = models.CharField(max_length=255, verbose_name="Ítem del checklist")
    orden = models.PositiveIntegerField(default=0, verbose_name="Orden")
    activo = models.BooleanField(default=True, verbose_name="Activo")
    obligatorio = models.BooleanField(default=True, verbose_name="Obligatorio")

    class Meta:
        ordering = ['tipo', 'orden', 'id']
        verbose_name = "Ítem de Checklist"
        verbose_name_plural = "Ítems de Checklist"

    def __str__(self):
        return f"[{self.get_tipo_display()}] {self.texto}"


class RespuestaChecklist(models.Model):
    item = models.ForeignKey(ItemChecklist, on_delete=models.CASCADE, related_name='respuestas')
    orden_vibracion = models.ForeignKey(
        OrdenVibracion, null=True, blank=True,
        on_delete=models.CASCADE, related_name='respuestas_checklist'
    )
    registro_calibracion = models.ForeignKey(
        RegistroCalibracion, null=True, blank=True,
        on_delete=models.CASCADE, related_name='respuestas_checklist'
    )
    cumplido = models.BooleanField(default=False)
    observacion = models.TextField(blank=True, null=True)
    fecha_registro = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Respuesta de Checklist"
        verbose_name_plural = "Respuestas de Checklist"
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(orden_vibracion__isnull=False, registro_calibracion__isnull=True) |
                    models.Q(orden_vibracion__isnull=True, registro_calibracion__isnull=False)
                ),
                name='respuesta_checklist_un_solo_destino'
            )
        ]

    def __str__(self):
        destino = self.orden_vibracion or self.registro_calibracion
        return f"{self.item.texto} -> {destino} ({'OK' if self.cumplido else 'NO'})"
