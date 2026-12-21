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
# 2. REGISTRO DE USUARIO (ahora queda PENDIENTE)
# ==========================================
def registro_usuario(request):
    if request.method == 'POST':
        form = RegistroUsuarioForm(request.POST)
        if form.is_valid():
            # 1) Usuario INACTIVO hasta que el admin apruebe
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password=form.cleaned_data['password1'],
                first_name=form.cleaned_data['nombre_completo'],
                is_active=False,
                is_staff=False,
            )

            # 2) Perfil en estado PENDIENTE
            perfil, created = PerfilUsuario.objects.get_or_create(user=user)
            perfil.telefono = form.cleaned_data['telefono']
            perfil.nombre_completo = form.cleaned_data['nombre_completo']
            perfil.rol = 'TECNICO'  # valor inicial; el admin lo ajustará al aprobar
            perfil.estado_solicitud = 'PENDIENTE'
            perfil.fecha_solicitud = timezone.now()
            perfil.save()

            # 3) Correo al solicitante: "pendiente de aprobación"
            try:
                asunto = "Solicitud de registro recibida - Austral V&T ERP"
                mensaje_html = f"""
                <html>
                <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; padding: 20px;">
                    <div style="max-width: 600px; margin: 0 auto; background-color: #ffffff; border-radius: 8px; padding: 30px; box-shadow: 0 2px 8px rgba(0,0,0,0.1);">
                        <h2 style="color: #4a7c9e; text-align: center; margin-top: 0;">
                            Solicitud recibida
                        </h2>
                        <p>Hola <strong>{form.cleaned_data['nombre_completo']}</strong>,</p>
                        <p>Tu solicitud de registro en el sistema ERP de Austral V&T ha sido recibida correctamente.</p>
                        <p><strong>Tu cuenta está a la espera de ser aprobada por un administrador.</strong></p>
                        <div style="background-color: #f8f9fa; border-left: 4px solid #4a7c9e; padding: 15px; margin: 20px 0; border-radius: 4px;">
                            <h3 style="color: #4a7c9e; margin-top: 0;">Datos de tu solicitud</h3>
                            <ul style="list-style: none; padding: 0;">
                                <li style="padding: 5px 0;"><strong>Usuario:</strong> {form.cleaned_data['username']}</li>
                                <li style="padding: 5px 0;"><strong>Correo:</strong> {form.cleaned_data['email']}</li>
                                <li style="padding: 5px 0;"><strong>Teléfono:</strong> {form.cleaned_data['telefono']}</li>
                            </ul>
                        </div>
                        <p>Te notificaremos por este medio cuando tu cuenta sea activada.</p>
                        <hr style="border: none; border-top: 1px solid #eee; margin: 25px 0;">
                        <p style="color: #888; font-size: 0.9em; text-align: center;">
                            Este es un correo automático, por favor no responder.
                        </p>
                        <p style="color: #888; font-size: 0.8em; text-align: center; margin-bottom: 0;">
                            <strong>Austral V&T ERP</strong> - Sistema de gestión
                        </p>
                    </div>
                </body>
                </html>
                """
                send_mail(
                    asunto,
                    strip_tags(mensaje_html),
                    settings.DEFAULT_FROM_EMAIL,
                    [form.cleaned_data['email']],
                    html_message=mensaje_html,
                    fail_silently=True,
                )
            except Exception as e:
                print(f"⚠️ Error enviando correo al solicitante: {e}")

            # 4) (Opcional) Notificar a los administradores
            try:
                admins_qs = User.objects.filter(
                    Q(is_superuser=True) | Q(perfil__rol='ADMIN'),
                    is_active=True,
                ).exclude(email='').distinct()
                emails_admins = list(admins_qs.values_list('email', flat=True))
                if emails_admins:
                    send_mail(
                        "Nueva solicitud de registro pendiente",
                        f"El usuario {user.username} ({user.email}) ha solicitado registro. "
                        f"Revísalo en el panel: /panel-admin/solicitudes/",
                        settings.DEFAULT_FROM_EMAIL,
                        emails_admins,
                        fail_silently=True,
                    )
            except Exception as e:
                print(f"⚠️ Error notificando a administradores: {e}")

            messages.success(
                request,
                "¡Solicitud registrada! Tu cuenta queda pendiente de aprobación. "
                "Te avisaremos por correo cuando el administrador la revise."
            )
            return redirect('logistica:registro_exitoso')
    else:
        form = RegistroUsuarioForm()

    return render(request, 'logistica/registro.html', {'form': form})


def registro_exitoso(request):
    return render(request, 'logistica/registro_exitoso.html')


# ==========================================
# 3. VISTA AJAX PARA AUTOCOMPLETAR CLIENTE Y SERVICIO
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
# 4. VISTA AJAX PARA VERIFICAR DIAGNÓSTICO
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
