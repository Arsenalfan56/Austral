from django.contrib import messages
from django.db.models import Avg, Max
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from logistica.models import (
    RegistroInforme,
    RegistroCalibracion,
    OrdenVibracion,
    DiagnosticoPredictivo,
)
from logistica.forms import (
    RegistroCalibracionForm,
    OrdenVibracionForm,
    DiagnosticoPredictivoForm,
    RegistroInformeForm,
)
from .decorators import rol_requerido


# ==========================================================
# DASHBOARD PRINCIPAL
# ==========================================================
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

    # ----------------------------------------------------------
    # Acciones recientes: últimos 2 registros de cada módulo
    # ----------------------------------------------------------
    acciones = []

    for obj in RegistroCalibracion.objects.order_by('-id')[:2]:
        acciones.append({
            'id': obj.id,
            'titulo': f'Calibración: {obj}',
            'icono': 'fa-sliders',
            'detalle': 'Calibración',
            'url': reverse('panel_ingeniero:calibracion_editar', args=[obj.pk]),
        })

    for obj in OrdenVibracion.objects.order_by('-id')[:2]:
        acciones.append({
            'id': obj.id,
            'titulo': f'Orden de vibración: {obj}',
            'icono': 'fa-wave-square',
            'detalle': 'Vibración',
            'url': reverse('panel_ingeniero:orden_editar', args=[obj.pk]),
        })

    for obj in DiagnosticoPredictivo.objects.order_by('-id')[:2]:
        acciones.append({
            'id': obj.id,
            'titulo': f'Diagnóstico: {obj}',
            'icono': 'fa-chart-line',
            'detalle': 'Diagnóstico',
            'url': reverse('panel_ingeniero:diagnostico_editar', args=[obj.pk]),
        })

    for obj in RegistroInforme.objects.order_by('-id')[:2]:
        acciones.append({
            'id': obj.id,
            'titulo': f'Informe: {obj}',
            'icono': 'fa-file-lines',
            'detalle': 'Informe',
            'url': reverse('panel_ingeniero:informe_editar', args=[obj.pk]),
        })

    return render(request, 'panel_ingeniero/dashboard.html', {
        'total_calibraciones': total_calibraciones,
        'calibraciones_efectivas': calibraciones_efectivas,
        'pct_calibraciones': pct_calibraciones,
        'total_ordenes_vibracion': total_ordenes_vibracion,
        'ordenes_efectivas': ordenes_efectivas,
        'pct_vibracion': pct_vibracion,
        'total_diagnosticos': total_diagnosticos,
        'total_informes': total_informes,
        'acciones_recientes': acciones,
    })


# ==========================================================
# CALIBRACIONES: LISTA + CREAR / EDITAR
# ==========================================================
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
def calibracion_form(request, pk=None):
    obj = get_object_or_404(RegistroCalibracion, pk=pk) if pk else None
    form = RegistroCalibracionForm(request.POST or None, instance=obj)

    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        if hasattr(form, 'save_respuestas'):
            form.save_respuestas(saved)
        messages.success(request, 'Calibración guardada correctamente.')
        return redirect('panel_ingeniero:calibraciones_lista')

    return render(request, 'panel_ingeniero/registro_form.html', {
        'form': form,
        'titulo': 'Editar Calibración' if obj else 'Nueva Calibración',
        'subtitulo': 'Evalúa precisión, confiabilidad y cumplimiento de estándares.',
        'cancel_url': 'panel_ingeniero:calibraciones_lista',
    })


# ==========================================================
# ÓRDENES DE VIBRACIÓN: LISTA + CREAR / EDITAR
# ==========================================================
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
def orden_form(request, pk=None):
    obj = get_object_or_404(OrdenVibracion, pk=pk) if pk else None
    form = OrdenVibracionForm(request.POST or None, instance=obj)

    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        if hasattr(form, 'save_respuestas'):
            form.save_respuestas(saved)
        messages.success(request, 'Orden de vibración guardada correctamente.')
        return redirect('panel_ingeniero:ordenes_lista')

    return render(request, 'panel_ingeniero/registro_form.html', {
        'form': form,
        'titulo': 'Editar Orden de Vibración' if obj else 'Nueva Orden de Vibración',
        'subtitulo': 'Verifica diagnóstico completo, cumplimiento de estándares y registro estructurado.',
        'cancel_url': 'panel_ingeniero:ordenes_lista',
    })


# ==========================================================
# DIAGNÓSTICOS PREDICTIVOS: LISTA + CREAR / EDITAR
# ==========================================================
@rol_requerido('ADMIN', 'INGENIERO')
def diagnosticos_lista(request):
    diagnosticos = DiagnosticoPredictivo.objects.all().order_by('-id')
    total = diagnosticos.count()
    avg_min = round(diagnosticos.aggregate(avg=Avg('tiempo_total_minutos'))['avg'] or 0, 1)
    max_min = diagnosticos.aggregate(m=Max('tiempo_total_minutos'))['m'] or 0
    con_tiempo = diagnosticos.filter(tiempo_total_minutos__gt=0).count()

    return render(request, 'panel_ingeniero/diagnosticos_lista.html', {
        'diagnosticos': diagnosticos,
        'total': total,
        'avg_min': avg_min,
        'max_min': max_min,
        'con_tiempo': con_tiempo,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def diagnostico_form(request, pk=None):
    obj = get_object_or_404(DiagnosticoPredictivo, pk=pk) if pk else None
    form = DiagnosticoPredictivoForm(request.POST or None, instance=obj)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Diagnóstico predictivo guardado correctamente.')
        return redirect('panel_ingeniero:diagnosticos_lista')

    return render(request, 'panel_ingeniero/registro_form.html', {
        'form': form,
        'titulo': 'Editar Diagnóstico Predictivo' if obj else 'Nuevo Diagnóstico Predictivo',
        'subtitulo': 'Define el equipo y su ventana de tiempo (inicio y fin).',
        'cancel_url': 'panel_ingeniero:diagnosticos_lista',
    })


# ==========================================================
# REGISTROS DE INFORMES: LISTA + CREAR / EDITAR
# ==========================================================
@rol_requerido('ADMIN', 'INGENIERO')
def informes_lista(request):
    informes = RegistroInforme.objects.all().order_by('-id')
    total = informes.count()
    avg_horas = round(informes.aggregate(avg=Avg('tiempo_generacion_horas'))['avg'] or 0, 2)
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
def informe_form(request, pk=None):
    obj = get_object_or_404(RegistroInforme, pk=pk) if pk else None
    form = RegistroInformeForm(request.POST or None, instance=obj)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Registro de informe guardado correctamente.')
        return redirect('panel_ingeniero:informes_lista')

    return render(request, 'panel_ingeniero/registro_form.html', {
        'form': form,
        'titulo': 'Editar Registro de Informe' if obj else 'Nuevo Registro de Informe',
        'subtitulo': 'Registra el informe técnico asociado al diagnóstico del equipo.',
        'cancel_url': 'panel_ingeniero:informes_lista',
    })


# ==========================================================
# REPORTES BI
# ==========================================================
@rol_requerido('ADMIN', 'INGENIERO')
def reportes_bi(request):
    # === RECONSTRUIDO ===
    # Ajusta estos nombres de contexto si tu plantilla bi.html usa otros.
    total_calibraciones = RegistroCalibracion.objects.count()
    calibraciones_efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    pct_calibraciones = round((calibraciones_efectivas / total_calibraciones) * 100, 1) if total_calibraciones else 0

    total_ordenes_vibracion = OrdenVibracion.objects.count()
    ordenes_efectivas = OrdenVibracion.objects.filter(es_efectiva=True).count()
    pct_vibracion = round((ordenes_efectivas / total_ordenes_vibracion) * 100, 1) if total_ordenes_vibracion else 0

    total_diagnosticos = DiagnosticoPredictivo.objects.count()
    avg_min = round(DiagnosticoPredictivo.objects.aggregate(avg=Avg('tiempo_total_minutos'))['avg'] or 0, 1)
    max_min = DiagnosticoPredictivo.objects.aggregate(m=Max('tiempo_total_minutos'))['m'] or 0

    total_informes = RegistroInforme.objects.count()
    avg_horas = round(RegistroInforme.objects.aggregate(avg=Avg('tiempo_generacion_horas'))['avg'] or 0, 2)
    max_horas = RegistroInforme.objects.aggregate(m=Max('tiempo_generacion_horas'))['m'] or 0

    return render(request, 'panel_ingeniero/bi.html', {
        'total_calibraciones': total_calibraciones,
        'calibraciones_efectivas': calibraciones_efectivas,
        'pct_calibraciones': pct_calibraciones,
        'total_ordenes_vibracion': total_ordenes_vibracion,
        'ordenes_efectivas': ordenes_efectivas,
        'pct_vibracion': pct_vibracion,
        'total_diagnosticos': total_diagnosticos,
        'avg_min': avg_min,
        'max_min': max_min,
        'total_informes': total_informes,
        'avg_horas': avg_horas,
        'max_horas': max_horas,
    })
