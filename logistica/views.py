# logistica/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.conf import settings
from django.utils.html import strip_tags
from django.utils import timezone
from django.db import IntegrityError
from django.db.models import Avg, Q
from django.http import JsonResponse

from .models import (
    Equipo, RegistroCalibracion, OrdenVibracion,
    PerfilUsuario, DiagnosticoPredictivo
)
from .forms import RegistroUsuarioForm
from paneles.decorators import rol_requerido


def _usuario_previo_reutilizable(user):
    """
    True si el usuario está inactivo y su perfil permite reutilizar
    su correo/usuario porque fue desactivado, rechazado o aprobado pero inactivo.
    No permite reutilizar usuarios PENDIENTES.
    """
    if user.is_active:
        return False
    perfil = getattr(user, 'perfil', None)
    if not perfil:
        return False
    return perfil.estado_solicitud in ('DESACTIVADO', 'RECHAZADO', 'APROBADO')


def _eliminar_usuarios_reutilizables(username, email):
    """
    Elimina usuarios anteriores que estén inactivos y sean reutilizables
    y que coincidan con el username o email que se está intentando registrar.
    """
    query = Q(pk__in=[])  # siempre falso, para poder usar OR
    if username:
        query |= Q(username__iexact=username)
    if email:
        query |= Q(email__iexact=email)

    usuarios = User.objects.filter(query).distinct()
    for u in usuarios:
        if _usuario_previo_reutilizable(u):
            u.delete()


# ==========================================
# 1. DASHBOARD BI
# ==========================================
@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_bi(request):
    total_equipos = Equipo.objects.count()
    total_calibraciones = RegistroCalibracion.objects.count()
    total_ordenes = OrdenVibracion.objects.count()

    calib_efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    porcentaje_efectivas = (
        round((calib_efectivas / total_calibraciones * 100), 1)
        if total_calibraciones > 0 else 0
    )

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
# 2. REGISTRO DE USUARIO (PENDIENTE DE APROBACIÓN)
# ==========================================
def registro_usuario(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            cd = form.cleaned_data
            username = cd.get('username', '').strip()
            email = (cd.get('email') or '').strip().lower()
            password = cd.get('password1', '')
            nombre = cd.get('nombre_completo', '') or username
            telefono = cd.get('telefono', '')

            # Elimina usuarios anteriores desactivados/rechazados que coincidan
            # con el mismo username o correo, para permitir reutilizarlos.
            _eliminar_usuarios_reutilizables(username, email)

            if User.objects.filter(username__iexact=username).exists():
                messages.error(request, 'Ese nombre de usuario ya existe. Elige otro.')
                return render(request, 'logistica/registro.html', {'form': form})

            if email and User.objects.filter(email__iexact=email).exists():
                messages.error(request, 'Ese correo electrónico ya está registrado.')
                return render(request, 'logistica/registro.html', {'form': form})

            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=nombre,
                    is_active=False,
                    is_staff=False,
                )

                perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
                perfil.telefono = telefono
                perfil.nombre_completo = nombre
                perfil.rol = 'TECNICO'
                perfil.estado_solicitud = 'PENDIENTE'
                perfil.fecha_solicitud = timezone.now()
                perfil.save()

            except IntegrityError:
                messages.error(request, 'Ya existe un usuario o correo con esos datos.')
                return render(request, 'logistica/registro.html', {'form': form})
            except Exception as e:
                print(f"⚠️ Error en registro_usuario: {e}")
                messages.error(request, f'No se pudo completar el registro: {e}')
                return render(request, 'logistica/registro.html', {'form': form})

            # Correo opcional (no bloquea el registro si falla)
            try:
                send_mail(
                    "Solicitud de registro recibida - Austral V&T ERP",
                    f"Hola {nombre}, tu solicitud fue recibida y está a la espera de la aprobación del administrador.",
                    getattr(settings, 'DEFAULT_FROM_EMAIL', '09racl@gmail.com'),
                    [email] if email else [],
                    fail_silently=True,
                )
            except Exception as e:
                print(f"⚠️ Error enviando correo: {e}")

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


# ==========================================
# 3. AJAX: AUTOCOMPLETAR CLIENTE Y SERVICIO
# ==========================================
def obtener_cliente_por_equipo(request):
    equipo_param = request.GET.get('equipo', None)
    if not equipo_param:
        return JsonResponse({'cliente': None, 'servicio': None, 'error': 'No se proporcionó un equipo'}, status=400)

    partes = equipo_param.split('|')
    equipo = partes[0] if len(partes) > 0 else None
    cliente_esperado = partes[1] if len(partes) > 1 else None
    codigo_esperado = partes[2] if len(partes) > 2 else None

    qs_calibracion = RegistroCalibracion.objects.filter(equipo=equipo)
    if cliente_esperado:
        qs_calibracion = qs_calibracion.filter(cliente=cliente_esperado)
    if codigo_esperado:
        qs_calibracion = qs_calibracion.filter(codigo_orden=codigo_esperado)
    registro = qs_calibracion.first()
    if registro:
        return JsonResponse({
            'cliente': registro.cliente,
            'servicio': 'calibracion',
            'codigo_orden': registro.codigo_orden,
            'origen': 'calibracion'
        })

    qs_vibracion = OrdenVibracion.objects.filter(equipo=equipo)
    if cliente_esperado:
        qs_vibracion = qs_vibracion.filter(cliente=cliente_esperado)
    if codigo_esperado:
        qs_vibracion = qs_vibracion.filter(codigo_orden=codigo_esperado)
    orden = qs_vibracion.first()
    if orden:
        return JsonResponse({
            'cliente': orden.cliente,
            'servicio': 'vibracion',
            'codigo_orden': orden.codigo_orden,
            'origen': 'vibracion'
        })

    registro = RegistroCalibracion.objects.filter(equipo=equipo).first()
    if registro:
        return JsonResponse({
            'cliente': registro.cliente,
            'servicio': 'calibracion',
            'codigo_orden': registro.codigo_orden,
            'origen': 'calibracion'
        })

    orden = OrdenVibracion.objects.filter(equipo=equipo).first()
    if orden:
        return JsonResponse({
            'cliente': orden.cliente,
            'servicio': 'vibracion',
            'codigo_orden': orden.codigo_orden,
            'origen': 'vibracion'
        })

    return JsonResponse({'cliente': None, 'servicio': None, 'error': 'No se encontró cliente para este equipo'}, status=404)


# ==========================================
# 4. AJAX: VERIFICAR DIAGNÓSTICO
# ==========================================
def obtener_diagnostico(request):
    equipo_param = request.GET.get('equipo', None)
    if not equipo_param:
        return JsonResponse({'tiene_diagnostico': False, 'error': 'No se proporcionó un equipo'}, status=400)

    partes = equipo_param.split('|')
    equipo_codigo = partes[0] if len(partes) > 0 else None
    cliente = partes[1] if len(partes) > 1 else None
    codigo_orden = partes[2] if len(partes) > 2 else None

    mapa_equipos = {}
    mapa_equipos.update(dict(RegistroCalibracion.OPCIONES_EQUIPO_CALIBRACION))
    mapa_equipos.update(dict(OrdenVibracion.OPCIONES_EQUIPO_VIBRACION))
    equipo_nombre = mapa_equipos.get(equipo_codigo, equipo_codigo)

    qs = DiagnosticoPredictivo.objects.filter(
        Q(equipo=equipo_codigo) | Q(equipo=equipo_nombre),
        fecha_fin__isnull=False
    )

    if cliente:
        qs = qs.filter(cliente=cliente)

    if codigo_orden:
        qs = qs.filter(codigo_orden=codigo_orden)

    ultimo_diagnostico = qs.order_by('-fecha_fin').first()

    if not ultimo_diagnostico:
        qs_fallback = DiagnosticoPredictivo.objects.filter(
            Q(equipo=equipo_codigo) | Q(equipo=equipo_nombre),
            fecha_fin__isnull=False
        )
        if cliente:
            qs_fallback = qs_fallback.filter(cliente=cliente)
        ultimo_diagnostico = qs_fallback.order_by('-fecha_fin').first()

    if ultimo_diagnostico and ultimo_diagnostico.fecha_fin:
        fecha_local = timezone.localtime(ultimo_diagnostico.fecha_fin)
        return JsonResponse({
            'tiene_diagnostico': True,
            'fecha_fin': fecha_local.strftime('%Y-%m-%dT%H:%M'),
            'debug_equipo_encontrado': ultimo_diagnostico.equipo,
        })
    else:
        return JsonResponse({
            'tiene_diagnostico': False,
            'debug_buscado': {
                'equipo_codigo': equipo_codigo,
                'equipo_nombre': equipo_nombre,
                'cliente': cliente,
                'codigo_orden': codigo_orden,
            }
        })


# ==========================================
# 5. AJAX: CONSULTAR ESTADO DE SOLICITUD
# ==========================================
def api_estado_solicitud(request):
    username = request.GET.get('username', '').strip()
    correo = request.GET.get('correo', '').strip()

    if not username and not correo:
        response = JsonResponse({'estado': 'pendiente'})
        response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    query = Q()
    if username:
        query |= Q(username__iexact=username)
    if correo:
        query |= Q(email__iexact=correo)

    user = User.objects.filter(query).first()
    if not user:
        response = JsonResponse({'estado': 'pendiente'})
        response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
        return response

    perfil = getattr(user, 'perfil', None)
    estado_perfil = (getattr(perfil, 'estado_solicitud', '') or '').upper()

    # Cuenta aprobada y activa
    if user.is_active and estado_perfil != 'DESACTIVADO':
        estado = 'aprobado'
    # Solicitud rechazada
    elif estado_perfil == 'RECHAZADO':
        estado = 'rechazado'
    # Cuenta desactivada (marcada como DESACTIVADO o estaba APROBADA y quedó inactiva)
    elif estado_perfil == 'DESACTIVADO' or (estado_perfil == 'APROBADO' and not user.is_active):
        estado = 'desactivado'
    # En espera de aprobación
    else:
        estado = 'pendiente'

    response = JsonResponse({'estado': estado})
    response['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response
