from datetime import timedelta
from io import StringIO

from django.apps import apps
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.management import call_command
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_POST

from logistica.models import PerfilUsuario
from .decorators import rol_requerido
from .models import RegistroAcceso
from .forms import UsuarioCrearForm, UsuarioEditarForm


def _count(model_name):
    try:
        return apps.get_model('logistica', model_name).objects.count()
    except LookupError:
        return 0


@rol_requerido('ADMIN')
def dashboard_admin(request):
    context = {
        'total_usuarios': User.objects.count(),
        'usuarios_activos': User.objects.filter(is_active=True).count(),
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

    usuario.is_active = not usuario.is_active
    usuario.save(update_fields=['is_active'])
    estado = 'activado' if usuario.is_active else 'desactivado'
    messages.success(request, f'Usuario {usuario.username} {estado}.')
    return redirect('panel_admin:usuarios_lista')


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

    # Evita que un valor <= 0 borre registros recientes por error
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
