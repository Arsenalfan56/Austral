# logistica/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User, Group
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags
from django.utils import timezone
from django.db.models import Avg, Q
from django.http import JsonResponse
from .models import Equipo, RegistroCalibracion, OrdenVibracion, PerfilUsuario, DiagnosticoPredictivo
from .forms import RegistroUsuarioForm
from paneles.decorators import rol_requerido


# ==========================================
# 1. DASHBOARD BI
# ==========================================
@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_bi(request):
    total_equipos = Equipo.objects.count()
    total_calibraciones = RegistroCalibracion.objects.count()
    total_ordenes = OrdenVibracion.objects.count()

    calib_efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    porcentaje_efectivas = round((calib_efectivas / total_calibraciones * 100), 1) if total_calibraciones > 0 else 0

    ordenes_completadas = total_ordenes
    ordenes_pendientes = 0

    tiempo_promedio = DiagnosticoPredictivo.objects.filter(
        tiempo_total_minutos__gt=0
    ).aggregate(prom=Avg('tiempo_total_minutos'))['prom'] or 0

    context = {
        'totales': {
            'equipos': total_equipos,
            'calibraciones': total_calibraciones,
            'ordenes': total_ordenes,
            'diagnosticos': DiagnosticoPredictivo.objects.count(),
            'informes': 0,
        },
        'porcentaje_efectivas': porcentaje_efectivas,
        'calib_efectivas': calib_efectivas,
        'ordenes_completadas': ordenes_completadas,
        'ordenes_pendientes': ordenes_pendientes,
        'tiempo_promedio_diag': round(tiempo_promedio, 1),
    }

    return render(request, 'logistica/dashboard.html', context)


# ==========================================
# 2. REGISTRO DE USUARIO (queda PENDIENTE)
# ==========================================
def registro_usuario(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            username = cd.get('username', '').strip()
            email = cd.get('email', '').strip()
            password = cd.get('password1', '')
            nombre = cd.get('nombre_completo', '') or username
            telefono = cd.get('telefono', '')

            # Validar duplicados antes de crear (evita IntegrityError -> 500)
            if User.objects.filter(username__iexact=username).exists():
                messages.error(request, 'Ese nombre de usuario ya existe. Elige otro.')
                return render(request, 'logistica/registro.html', {'form': form})

            if email and User.objects.filter(email__iexact=email).exists():
                messages.error(request, 'Ese correo electrónico ya está registrado.')
                return render(request, 'logistica/registro.html', {'form': form})

            try:
                # 1) Usuario INACTIVO hasta aprobación
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=nombre,
                    is_active=False,
                    is_staff=False,
                )

                # 2) Perfil en estado PENDIENTE
                perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
                perfil.telefono = telefono
                perfil.nombre_completo = nombre
                perfil.rol = 'TECNICO'
                perfil.estado_solicitud = 'PENDIENTE'
                perfil.fecha_solicitud = timezone.now()
                perfil.save()

            except Exception as e:
                print(f"⚠️ Error creando usuario en registro: {e}")
                messages.error(request, f'No se pudo completar el registro: {e}')
                return render(request, 'logistica/registro.html', {'form': form})

            # NOTA: No se envía correo aquí para evitar que Render bloquee SMTP
            # y devuelva 500/timeout al registrar.

            return render(request, 'logistica/registro_exitoso.html', {
                'nombre': nombre,
                'username': username,
                'correo': email,
            })
    else:
        form = RegistroUsuarioForm()

    return render(request, 'logistica/registro.html', {'form': form})


def registro_exitoso(request):
    return render(request, 'logistica/registro_exitoso.html')
