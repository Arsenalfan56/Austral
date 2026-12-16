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
    # Calibraciones (Fase I)
    total_calibraciones = RegistroCalibracion.objects.count()
    calibraciones_efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    pct_calibraciones = round((calibraciones_efectivas / total_calibraciones) * 100, 1) if total_calibraciones else 0

    # Órdenes de Vibración (Fase II)
    total_ordenes_vibracion = OrdenVibracion.objects.count()
    ordenes_efectivas = OrdenVibracion.objects.filter(es_efectiva=True).count()
    pct_vibracion = round((ordenes_efectivas / total_ordenes_vibracion) * 100, 1) if total_ordenes_vibracion else 0

    # Diagnósticos e Informes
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
def reportes_bi(request):
    return render(request, 'panel_ingeniero/bi.html', {
        'total_calibraciones': RegistroCalibracion.objects.count(),
        'total_ordenes_vibracion': OrdenVibracion.objects.count(),
        'total_diagnosticos': DiagnosticoPredictivo.objects.count(),
        'total_informes': RegistroInforme.objects.count(),
    })
