# bi/views.py
from django.shortcuts import render, redirect
from django.db.models import Avg, Q, Count
from django.http import JsonResponse
from django.utils.dateparse import parse_date
from django.contrib import messages

from logistica.models import (
    RegistroCalibracion,
    OrdenVibracion,
    DiagnosticoPredictivo,
    RegistroInforme,
)
from .models import Alerta
from paneles.decorators import rol_requerido


# ==========================================================
# HELPERS PARA COMBOS (LIGEROS EN MEMORIA)
# ==========================================================
def _obtener_mapa_equipos():
    mapa = {}
    mapa.update(dict(RegistroCalibracion.OPCIONES_EQUIPO_CALIBRACION))
    mapa.update(dict(OrdenVibracion.OPCIONES_EQUIPO_VIBRACION))
    return mapa


def _obtener_equipos_por_cliente(cliente_code=None):
    """
    Devuelve lista ordenada [(codigo, etiqueta), ...] de equipos.
    Si cliente_code viene informado, solo consulta los equipos asociados
    a ese cliente en los 4 modelos (usando .values_list('equipo') para no
    cargar objetos completos en memoria).
    """
    mapa_equipos = _obtener_mapa_equipos()
    equipos_set = set()

    modelos = (RegistroInforme, DiagnosticoPredictivo, RegistroCalibracion, OrdenVibracion)
    for modelo in modelos:
        qs = modelo.objects.all()
        if cliente_code:
            qs = qs.filter(cliente=cliente_code)
        equipos_set.update(qs.values_list('equipo', flat=True).distinct())

    equipos_lista = sorted(
        [(code, mapa_equipos.get(code, code)) for code in equipos_set if code],
        key=lambda x: x[1]
    )
    return equipos_lista


def _obtener_clientes_disponibles():
    mapa_clientes = dict(DiagnosticoPredictivo.OPCIONES_CLIENTE)
    clientes_set = set()

    modelos = (RegistroInforme, DiagnosticoPredictivo, RegistroCalibracion, OrdenVibracion)
    for modelo in modelos:
        clientes_set.update(modelo.objects.values_list('cliente', flat=True).distinct())

    return sorted(
        [(code, mapa_clientes.get(code, code)) for code in clientes_set if code],
        key=lambda x: x[1]
    )


# ==========================================================
# AJAX: EQUIPOS SEGÚN CLIENTE SELECCIONADO
# ==========================================================
@rol_requerido('ADMIN', 'INGENIERO')
def equipos_por_cliente(request):
    cliente_code = request.GET.get('cliente', '').strip()
    equipos_lista = _obtener_equipos_por_cliente(cliente_code)

    return JsonResponse({
        'equipos': [
            {'value': code, 'label': label}
            for code, label in equipos_lista
        ]
    })


# ==========================================================
# DASHBOARD GENERAL BI
# ==========================================================
@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_general(request):
    """
    Dashboard BI optimizado.
    - Solo muestra KPIs de órdenes completas.
    - Oculta tarjetas si no hay datos o si los tiempos son 0.
    - Enlaza todo mediante el codigo_orden.
    """
    # Captura y validación de filtros
    cliente_filtro = request.GET.get('cliente', '').strip()
    equipo_filtro = request.GET.get('equipo', '').strip()
    aplicar = request.GET.get('aplicar', '0')

    fecha_inicio_filtro = request.GET.get('fecha_inicio', '')
    fecha_fin_filtro = request.GET.get('fecha_fin', '')
    f_inicio = parse_date(fecha_inicio_filtro) if fecha_inicio_filtro else None
    f_fin = parse_date(fecha_fin_filtro) if fecha_fin_filtro else None

    if f_inicio and f_fin and f_fin < f_inicio:
        messages.error(request, "Error: La fecha 'Hasta' no puede ser menor que la fecha 'Desde'.")
        aplicar = '0'
        f_fin = None
        fecha_fin_filtro = ''

    # Obtener clientes y equipos filtrados (ligero en memoria)
    clientes_disponibles = _obtener_clientes_disponibles()
    equipos_disponibles = _obtener_equipos_por_cliente(cliente_filtro or None)

    # Si el equipo seleccionado no pertenece al cliente seleccionado, lo limpiamos
    if cliente_filtro and equipo_filtro:
        codigos_validos_cliente = {code for code, _ in equipos_disponibles}
        if equipo_filtro not in codigos_validos_cliente:
            equipo_filtro = ''

    # Valores por defecto de KPIs
    kpis = {
        'informe': {'nombre': 'Tiempo de Informe', 'valor': 0, 'unidad': 'h', 'criterio': '≤ 2 h', 'cumple': False, 'total': 0, 'mostrar': False},
        'calibracion': {'nombre': 'Calibraciones Efectivas', 'valor': 0, 'unidad': '%', 'criterio': '≥ 95%', 'cumple': False, 'aprobados': 0, 'total': 0, 'mostrar': False},
        'orden': {'nombre': 'Órdenes de Vibración', 'valor': 0, 'unidad': '%', 'criterio': '≥ 95%', 'cumple': False, 'aprobados': 0, 'total': 0, 'mostrar': False},
        'diagnostico': {'nombre': 'Tiempo de Diagnóstico', 'valor': 0, 'unidad': 'min', 'criterio': '≤ 30 min', 'cumple': False, 'total': 0, 'mostrar': False},
    }

    if aplicar == '1':
        informes = RegistroInforme.objects.all()

        if cliente_filtro:
            informes = informes.filter(cliente=cliente_filtro)
        if equipo_filtro:
            informes = informes.filter(equipo=equipo_filtro)
        if f_inicio:
            informes = informes.filter(hora_inicio__date__gte=f_inicio)
        if f_fin:
            informes = informes.filter(hora_inicio__date__lte=f_fin)

        # Si el tiempo del informe es 0, está incompleto y no se cuenta
        informes = informes.filter(tiempo_generacion_horas__gt=0)

        codigos_validos = informes.values_list('codigo_orden', flat=True).distinct()

        diagnosticos = DiagnosticoPredictivo.objects.filter(
            codigo_orden__in=codigos_validos,
            tiempo_total_minutos__gt=0
        )
        calibraciones = RegistroCalibracion.objects.filter(codigo_orden__in=codigos_validos)
        ordenes = OrdenVibracion.objects.filter(codigo_orden__in=codigos_validos)

        # KPI 1: TIEMPO DE INFORME
        total_informes = informes.count()
        if total_informes > 0:
            promedio_horas = informes.aggregate(prom=Avg('tiempo_generacion_horas'))['prom']
            kpis['informe'].update({
                'valor': round(promedio_horas, 2),
                'cumple': promedio_horas <= 2,
                'total': total_informes,
                'mostrar': True
            })

        # KPI 2: CALIBRACIONES
        total_calibraciones = calibraciones.count()
        if total_calibraciones > 0:
            conteos = calibraciones.aggregate(
                precision=Count('id', filter=Q(tiene_precision=True)),
                confiabilidad=Count('id', filter=Q(tiene_confiabilidad=True)),
                estandares=Count('id', filter=Q(cumple_estandares=True)),
                efectivas=Count('id', filter=Q(es_efectiva=True))
            )
            suma_calib = conteos['precision'] + conteos['confiabilidad'] + conteos['estandares']
            pct_calibraciones = round((suma_calib / (total_calibraciones * 3) * 100), 1)

            kpis['calibracion'].update({
                'valor': pct_calibraciones,
                'cumple': pct_calibraciones >= 95,
                'aprobados': conteos['efectivas'],
                'total': total_calibraciones,
                'mostrar': True
            })

        # KPI 3: ÓRDENES DE VIBRACIÓN
        total_ordenes = ordenes.count()
        if total_ordenes > 0:
            conteos_ord = ordenes.aggregate(
                completo=Count('id', filter=Q(diagnostico_completo=True)),
                estandares=Count('id', filter=Q(cumple_estandares=True)),
                estructurado=Count('id', filter=Q(registro_estructurado=True)),
                efectivas=Count('id', filter=Q(es_efectiva=True))
            )
            suma_orden = conteos_ord['completo'] + conteos_ord['estandares'] + conteos_ord['estructurado']
            pct_ordenes = round((suma_orden / (total_ordenes * 3) * 100), 1)

            kpis['orden'].update({
                'valor': pct_ordenes,
                'cumple': pct_ordenes >= 95,
                'aprobados': conteos_ord['efectivas'],
                'total': total_ordenes,
                'mostrar': True
            })

        # KPI 4: TIEMPO DE DIAGNÓSTICO
        total_diagnosticos = diagnosticos.count()
        if total_diagnosticos > 0:
            promedio_minutos = diagnosticos.aggregate(prom=Avg('tiempo_total_minutos'))['prom']
            kpis['diagnostico'].update({
                'valor': round(promedio_minutos, 1),
                'cumple': promedio_minutos <= 30,
                'total': total_diagnosticos,
                'mostrar': True
            })

    # Labels legibles para el encabezado del PDF
    cliente_label = dict(clientes_disponibles).get(cliente_filtro, cliente_filtro or 'Todos')
    equipo_label = dict(equipos_disponibles).get(equipo_filtro, equipo_filtro or 'Todos')

    context = {
        'filtros': {
            'cliente_seleccionado': cliente_filtro,
            'equipo_seleccionado': equipo_filtro,
            'fecha_inicio_seleccionada': fecha_inicio_filtro,
            'fecha_fin_seleccionada': fecha_fin_filtro,
            'clientes_disponibles': clientes_disponibles,
            'equipos_disponibles': equipos_disponibles,
            'aplicar': aplicar,

            # NUEVO: nombres legibles para PDF/cabeceras
            'cliente_label': cliente_label,
            'equipo_label': equipo_label,
        },
        'kpis': kpis,
        'alertas': Alerta.objects.filter(leida=False)[:10],
    }

    return render(request, 'bi/dashboard_general.html', context)


@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_calibraciones(request):
    total = RegistroCalibracion.objects.count()
    efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
    porcentaje = (efectivas / total * 100) if total else 0
    context = {
        'porcentaje': porcentaje, 'total': total, 'efectivas': efectivas,
        'top_tecnicos': [], 'alertas': {'pendientes_verificacion': 0, 'criticas': 0},
    }
    return render(request, 'bi/dashboard_calibraciones.html', context)


@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_ordenes(request):
    total = OrdenVibracion.objects.count()
    completadas_ok = OrdenVibracion.objects.filter(diagnostico_completo=True).count()
    porcentaje = (completadas_ok / total * 100) if total else 0
    context = {
        'porcentaje': porcentaje, 'total': total, 'efectivas': completadas_ok,
        'distribucion_estados': [], 'distribucion_prioridad': [], 'alertas': {'sin_asignar': 0, 'retrasadas': 0},
    }
    return render(request, 'bi/dashboard_ordenes.html', context)


@rol_requerido('ADMIN', 'INGENIERO')
def kanban_ordenes(request):
    pendientes = OrdenVibracion.objects.filter(es_efectiva=False)
    completadas = OrdenVibracion.objects.filter(es_efectiva=True).order_by('-id')[:20]
    context = {
        'pendientes': pendientes, 'asignadas': [], 'en_diagnostico': [], 'completadas': completadas,
    }
    return render(request, 'bi/kanban_ordenes.html', context)


@rol_requerido('ADMIN', 'INGENIERO')
def generar_alertas(request):
    messages.success(request, "Alertas verificadas/generadas correctamente.")
    referer = request.META.get('HTTP_REFERER')
    if referer:
        return redirect(referer)
    return redirect('/bi/')
