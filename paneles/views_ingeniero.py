from django.db.models import Avg, Max
from django.shortcuts import render

from logistica.models import (
    RegistroInforme,
    RegistroCalibracion,
    OrdenVibracion,
    DiagnosticoPredictivo,
)
from .decorators import rol_requerido


@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_ingeniero(request):
    total_calibraciones = RegistroCalibracion.objects.count()
    calibraciones_efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    pct_calibraciones = round((calibraciones_efectivas / total_calibraciones) * 100, 1) if total_calibraciones else 0

    total_ordenes_vibracion = OrdenVibracion.objects.count()
    ordenes_efectivas = OrdenVibracion.objects.filter(es_efectiva=True).count()
    pct_vibracion = round((ordenes_efectivas / total_ordenes_vibracion) * 100, 1) if total_ordenes_vibracion else 0

    total_diagnosticos = DiagnosticoPredictivo.objects.count()
    total_informes = RegistroInforme.objects.count()

    return render(request, 'panel_ingeniero/dashboard.html', {
        'total_calibraciones': total_calibraciones,
        'calibraciones_efectivas': calibraciones_efectivas,
        'pct_calibraciones': pct_calibraciones,
        'total_ordenes_vibracion': total_ordenes_vibracion,
        'ordenes_efectivas': ordenes_efectivas,
        'pct_vibracion': pct_vibracion,
        'total_diagnosticos': total_diagnosticos,
        'total_informes': total_informes,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def calibraciones_lista(request):
    calibraciones = RegistroCalibracion.objects.all().order_by('-id')
    total = calibraciones.count()
    efectivas = calibraciones.filter(es_efectiva=True).count()
    no_efectivas = total - efectivas
    pct = round((efectivas / total) * 100, 1) if total else 0

    return render(request, 'panel_ingeniero/calibraciones_lista.html', {
        'calibraciones': calibraciones,
        'total': total,
        'efectivas': efectivas,
        'no_efectivas': no_efectivas,
        'pct': pct,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def ordenes_lista(request):
    ordenes = OrdenVibracion.objects.all().order_by('-id')
    total = ordenes.count()
    efectivas = ordenes.filter(es_efectiva=True).count()
    no_efectivas = total - efectivas
    pct = round((efectivas / total) * 100, 1) if total else 0

    return render(request, 'panel_ingeniero/ordenes_lista.html', {
        'ordenes': ordenes,
        'total': total,
        'efectivas': efectivas,
        'no_efectivas': no_efectivas,
        'pct': pct,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def diagnosticos_lista(request):
    diagnosticos = DiagnosticoPredictivo.objects.all().order_by('-id')
    total = diagnosticos.count()

    avg_min = diagnosticos.aggregate(avg=Avg('tiempo_total_minutos'))['avg'] or 0
    avg_min = round(avg_min, 1)

    max_min = diagnosticos.aggregate(m=Max('tiempo_total_minutos'))['m'] or 0

    # Diagnósticos con tiempo registrado (> 0)
    con_tiempo = diagnosticos.filter(tiempo_total_minutos__gt=0).count()

    return render(request, 'panel_ingeniero/diagnosticos_lista.html', {
        'diagnosticos': diagnosticos,
        'total': total,
        'avg_min': avg_min,
        'max_min': max_min,
        'con_tiempo': con_tiempo,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def informes_lista(request):
    informes = RegistroInforme.objects.all().order_by('-id')
    total = informes.count()

    avg_horas = informes.aggregate(avg=Avg('tiempo_generacion_horas'))['avg'] or 0
    avg_horas = round(avg_horas, 2)

    max_horas = informes.aggregate(m=Max('tiempo_generacion_horas'))['m'] or 0

    con_tiempo = informes.filter(tiempo_generacion_horas__gt=0).count()

    return render(request, 'panel_ingeniero/informes_lista.html', {
        'informes': informes,
        'total': total,
        'avg_horas': avg_horas,
        'max_horas': max_horas,
        'con_tiempo': con_tiempo,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def reportes_bi(request):
    return render(request, 'panel_ingeniero/bi.html', {
        'total_calibraciones': RegistroCalibracion.objects.count(),
        'total_ordenes_vibracion': OrdenVibracion.objects.count(),
        'total_diagnosticos': DiagnosticoPredictivo.objects.count(),
        'total_informes': RegistroInforme.objects.count(),
    })
