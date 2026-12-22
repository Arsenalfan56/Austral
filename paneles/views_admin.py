# paneles/views_admin.py
from datetime import timedelta
from io import StringIO
import traceback

from django.apps import apps
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.mail import send_mail
from django.db.models import Q, Case, When, Value, IntegerField
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.utils.html import strip_tags
from django.views.decorators.http import require_POST

from logistica.models import PerfilUsuario
from .decorators import rol_requerido
from .models import RegistroAcceso
from .forms import UsuarioCrearForm, UsuarioEditarForm, _asignar_grupo


# ==========================================
# HELPERS
# ==========================================
ROL_LABELS = {
    'ADMIN': 'Administrador',
    'INGENIERO': 'Ingeniero',
    'TECNICO': 'Técnico',
}


def _count(model_name):
    try:
        return apps.get_model('logistica', model_name).objects.count()
    except LookupError:
        return 0


def _enviar_correo_estado(user, asunto, mensaje_html):
    """Envía correo HTML al usuario si tiene email configurado."""
    if not user.email:
        return
    try:
        send_mail(
            asunto,
            strip_tags(mensaje_html),
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            html_message=mensaje_html,
            fail_silently=True,
        )
    except Exception as e:
        print(f"⚠️ Error enviando correo a {user.email}: {e}")


def _plantilla_correo(titulo, color, cuerpo_html):
    return f"""
    <html>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
            <h2 style="color: {color}; text-align: center; margin-top: 0;">{titulo}</h2>
            {cuerpo_html}
            <hr style="border: none; border-top: 1px solid #eee; margin: 25px 0;">
            <p style="color: #888; font-size: 0.9em; text-align: center;">
                Este es un correo automático, por favor no responder.
            </p>
            <p style="color: #888; font-size: 0.8em; text-align: center; margin-bottom: 0;">
                <strong>Austral Vibrations &amp; Technologies C.A.</strong> - Sistema de gestión
            </p>
        </div>
    </body>
    </html>
    """


# ==========================================
# DASHBOARD
# ==========================================
@rol_requerido('ADMIN')
def dashboard_admin(request):
    context = {
        'total_usuarios': User.objects.count(),
        'usuarios_activos': User.objects.filter(is_active=True).count(),
        'solicitudes_pendientes': User.objects.filter(perfil__estado_solicitud='PENDIENTE').count(),
        'total_equipos': _count('Equipo'),
        'total_calibraciones': _count('RegistroCalibracion'),
        'total_ordenes': _count('OrdenVibracion'),
        'accesos_recientes': (
            RegistroAcceso.objects
            .select_related('usuario')
            .order_by('-fecha')[:10]
        ),
    }
    return render(request, 'panel_admin/dashboard.html', context)


# ==========================================
# SOLICITUDES PENDIENTES / HISTORIAL
# ==========================================
@rol_requerido('ADMIN')
def solicitudes_pendientes(request):
    # Mostramos pendientes primero (orden=0) y luego aprobadas/rechazadas recientes (orden=1)
    # Excluimos superusuarios y ADMIN para no llenar la tabla con cuentas administrativas.
    solicitudes = (
        User.objects
        .filter(perfil__estado_solicitud__in=['PENDIENTE', 'APROBADO', 'RECHAZADO'])
        .exclude(Q(is_superuser=True) | Q(perfil__rol='ADMIN'))
        .select_related('perfil')
        .annotate(
            orden=Case(
                When(perfil__estado_solicitud='PENDIENTE', then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by('orden', '-perfil__fecha_solicitud')[:60]
    )
    return render(request, 'panel_admin/solicitudes_pendientes.html', {
        'solicitudes': solicitudes,
    })


@rol_requerido('ADMIN')
@require_POST
def usuario_aprobar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    perfil = getattr(usuario, 'perfil', None)

    if not perfil or perfil.estado_solicitud != 'PENDIENTE':
        messages.error(request, 'Este usuario no tiene una solicitud pendiente.')
        return redirect('panel_admin:solicitudes_pendientes')

    rol = request.POST.get('rol')
    if rol not in ('TECNICO', 'INGENIERO'):
        messages.error(request, 'Rol no válido. Solo se permite Técnico o Ingeniero.')
        return redirect('panel_admin:solicitudes_pendientes')

    rol_label = ROL_LABELS.get(rol, rol)

    try:
        perfil.rol = rol
        perfil.estado_solicitud = 'APROBADO'
        perfil.save(update_fields=['rol', 'estado_solicitud'])

        usuario.is_active = True
        usuario.is_staff = (rol == 'TECNICO')  # Técnico usa /admin/, Ingeniero usa su panel
        usuario.save(update_fields=['is_active', 'is_staff'])

        _asignar_grupo(usuario, rol)
    except Exception as e:
        traceback.print_exc()
        messages.error(request, f'Error al aprobar la solicitud: {e}')
        return redirect('panel_admin:solicitudes_pendientes')

    nombre = getattr(perfil, 'nombre_completo', '') or usuario.first_name or usuario.username

    cuerpo = f"""
        <p>Hola <strong>{nombre}</strong>,</p>
        <p>¡Buenas noticias! Tu solicitud de registro fue <strong>aprobada</strong>.
        Ya puedes iniciar sesión en el sistema <strong>Austral Vibrations &amp; Technologies C.A.</strong>
        con el usuario y la contraseña que registraste en el formulario.</p>
        <div style="background-color: #f8f9fa; border-left: 4px solid #4a7c9e; padding: 15px; margin: 20px 0; border-radius: 4px;">
            <ul style="list-style: none; padding: 0; margin: 0;">
                <li style="padding: 5px 0;"><strong>Usuario:</strong> {usuario.username}</li>
                <li style="padding: 5px 0;"><strong>Correo:</strong> {usuario.email}</li>
                <li style="padding: 5px 0;"><strong>Rol asignado:</strong> {rol_label}</li>
            </ul>
        </div>
        <p>Ingresa desde: <a href="{request.build_absolute_uri('/login/')}">Iniciar sesión</a></p>
        <p>¡Bienvenido a Austral Vibrations &amp; Technologies C.A.!</p>
    """
    _enviar_correo_estado(
        usuario,
        "Registro exitoso - Austral Vibrations & Technologies C.A.",
        _plantilla_correo("¡Registro exitoso!", "#16a34a", cuerpo),
    )

    messages.success(request, f'Usuario {usuario.username} aprobado como {rol_label}.')
    return redirect('panel_admin:solicitudes_pendientes')


@rol_requerido('ADMIN')
@require_POST
def usuario_rechazar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    perfil = getattr(usuario, 'perfil', None)

    if not perfil or perfil.estado_solicitud != 'PENDIENTE':
        messages.error(request, 'Este usuario no tiene una solicitud pendiente.')
        return redirect('panel_admin:solicitudes_pendientes')

    try:
        perfil.estado_solicitud = 'RECHAZADO'
        perfil.save(update_fields=['estado_solicitud'])

        usuario.is_active = False
        usuario.save(update_fields=['is_active'])
    except Exception as e:
        traceback.print_exc()
        messages.error(request, f'Error al rechazar la solicitud: {e}')
        return redirect('panel_admin:solicitudes_pendientes')

    nombre = getattr(perfil, 'nombre_completo', '') or usuario.first_name or usuario.username

    cuerpo = f"""
        <p>Hola <strong>{nombre}</strong>,</p>
        <p>Lamentamos informarte que tu solicitud de registro <strong>no fue aprobada</strong>
        por el administrador de Austral Vibrations &amp; Technologies C.A.</p>
        <p>Si crees que se trata de un error, contacta al administrador del sistema.</p>
    """
    _enviar_correo_estado(
        usuario,
        "Solicitud de registro rechazada - Austral Vibrations & Technologies C.A.",
        _plantilla_correo("Solicitud rechazada", "#dc2626", cuerpo),
    )

    messages.success(request, f'Solicitud de {usuario.username} rechazada.')
    return redirect('panel_admin:solicitudes_pendientes')


# ==========================================
# GESTIÓN DE USUARIOS
# ==========================================
@rol_requerido('ADMIN')
def usuarios_lista(request):
    q = request.GET.get('q', '').strip()
    rol = request.GET.get('rol', '').strip()
    qs = User.objects.select_related('perfil').order_by('username')

    if q:
        qs = qs.filter(
            Q(username__icontains=q) |
            Q(email__icontains=q) |
            Q(first_name__icontains=q)
        )
    if rol:
        qs = qs.filter(perfil__rol=rol)

    return render(request, 'panel_admin/usuarios_lista.html', {
        'usuarios': qs,
        'q': q,
        'rol': rol,
        'roles': getattr(PerfilUsuario, 'ROL_CHOICES', [
            ('ADMIN', 'Administrador'),
            ('INGENIERO', 'Ingeniero'),
            ('TECNICO', 'Técnico'),
        ]),
    })


@rol_requerido('ADMIN')
def usuario_crear(request):
    form = UsuarioCrearForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Usuario creado correctamente.')
        return redirect('panel_admin:usuarios_lista')

    return render(request, 'panel_admin/usuario_form.html', {
        'form': form,
        'titulo': 'Crear usuario',
    })


@rol_requerido('ADMIN')
def usuario_editar(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    form = UsuarioEditarForm(request.POST or None, instance=usuario)

    if request.method == 'POST' and form.is_valid():
        perfil = getattr(usuario, 'perfil', None)

        if perfil and perfil.estado_solicitud == 'PENDIENTE' and form.cleaned_data.get('is_active'):
            messages.error(
                request,
                'Este usuario tiene una solicitud pendiente. Use el flujo de Aprobar/Rechazar en Solicitudes.'
            )
            return render(request, 'panel_admin/usuario_form.html', {
                'form': form,
                'titulo': f'Editar usuario: {usuario.username}',
            })

        form.save()
        messages.success(request, 'Usuario actualizado correctamente.')
        return redirect('panel_admin:usuarios_lista')

    return render(request, 'panel_admin/usuario_form.html', {
        'form': form,
        'titulo': f'Editar usuario: {usuario.username}',
    })


@rol_requerido('ADMIN')
@require_POST
def usuario_toggle(request, pk):
    usuario = get_object_or_404(User, pk=pk)
    if usuario == request.user:
        messages.error(request, 'No puedes desactivar tu propia cuenta.')
        return redirect('panel_admin:usuarios_lista')

    perfil = getattr(usuario, 'perfil', None)

    if perfil and perfil.estado_solicitud == 'PENDIENTE':
        messages.error(
            request,
            'Este usuario tiene una solicitud pendiente. Debe aprobarla o rechazarla desde Solicitudes.'
        )
        return redirect('panel_admin:usuarios_lista')

    usuario.is_active = not usuario.is_active
    usuario.save(update_fields=['is_active'])

    if perfil:
        if not usuario.is_active:
            perfil.estado_solicitud = 'DESACTIVADO'
            perfil.save(update_fields=['estado_solicitud'])

            cuerpo = f"""
                <p>Hola <strong>{perfil.nombre_completo or usuario.first_name or usuario.username}</strong>,</p>
                <p>Te informamos que tu cuenta en el sistema ERP de Austral V&amp;T ha sido <strong>desactivada</strong> por un administrador.</p>
                <p>Si tienes dudas o crees que se trata de un error, contacta al administrador del sistema.</p>
            """
            _enviar_correo_estado(
                usuario,
                "Tu cuenta ha sido desactivada - Austral Vibrations & Technologies C.A.",
                _plantilla_correo("Cuenta desactivada", "#dc2626", cuerpo),
            )
        else:
            perfil.estado_solicitud = 'APROBADO'
            perfil.save(update_fields=['estado_solicitud'])

            cuerpo = f"""
                <p>Hola <strong>{perfil.nombre_completo or usuario.first_name or usuario.username}</strong>,</p>
                <p>Tu cuenta en el sistema ERP de Austral V&amp;T ha sido <strong>reactivada</strong>. Ya puedes iniciar sesión con tus credenciales.</p>
            """
            _enviar_correo_estado(
                usuario,
                "Tu cuenta ha sido reactivada - Austral Vibrations & Technologies C.A.",
                _plantilla_correo("Cuenta reactivada", "#16a34a", cuerpo),
            )

    estado = 'activado' if usuario.is_active else 'desactivado'
    messages.success(request, f'Usuario {usuario.username} {estado}.')
    return redirect('panel_admin:usuarios_lista')


# ==========================================
# LOGS Y BD
# ==========================================
@rol_requerido('ADMIN')
def logs_acceso(request):
    qs = (
        RegistroAcceso.objects
        .select_related('usuario')
        .order_by('-fecha')
    )
    accion = request.GET.get('accion', '')
    if accion:
        qs = qs.filter(accion=accion)

    return render(request, 'panel_admin/logs.html', {
        'logs': qs[:500],
        'accion': accion,
        'acciones': RegistroAcceso.ACCIONES,
    })


@rol_requerido('ADMIN')
def gestion_bd(request):
    context = {
        'equipos': _count('Equipo'),
        'calibraciones': _count('RegistroCalibracion'),
        'ordenes': _count('OrdenVibracion'),
        'diagnosticos': _count('DiagnosticoPredictivo'),
        'informes': _count('RegistroInforme'),
        'usuarios': User.objects.count(),
        'accesos': RegistroAcceso.objects.count(),
    }
    return render(request, 'panel_admin/gestion_bd.html', context)


@rol_requerido('ADMIN')
@require_POST
def backup_bd(request):
    out = StringIO()
    call_command(
        'dumpdata',
        exclude=['contenttypes', 'auth.permission', 'sessions'],
        stdout=out,
        indent=2,
    )
    response = HttpResponse(out.getvalue(), content_type='application/json')
    response['Content-Disposition'] = 'attachment; filename="backup_austral.json"'
    return response


@rol_requerido('ADMIN')
@require_POST
def limpiar_bd(request):
    modelo = request.POST.get('modelo')
    try:
        dias = int(request.POST.get('dias', 30))
    except ValueError:
        dias = 30

    dias = max(1, dias)
    limite = timezone.now() - timedelta(days=dias)

    mapa = {
        'calibraciones': ('RegistroCalibracion', 'fecha_registro'),
        'ordenes': ('OrdenVibracion', 'fecha_registro'),
        'diagnosticos': ('DiagnosticoPredictivo', 'fecha_inicio'),
        'informes': ('RegistroInforme', 'hora_inicio'),
    }

    if modelo in mapa:
        name, campo = mapa[modelo]
        try:
            cls = apps.get_model('logistica', name)
            eliminados, _ = cls.objects.filter(**{f'{campo}__lt': limite}).delete()
            messages.success(request, f'{eliminados} registros eliminados.')
        except Exception:
            messages.error(request, 'No se pudo limpiar ese modelo (revisa el campo de fecha).')

    return redirect('panel_admin:gestion_bd')
