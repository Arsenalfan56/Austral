from django.contrib import messages
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST

from logistica.models import (
    ItemChecklist,
    RespuestaChecklist,
    RegistroInforme,
    RegistroCalibracion,
    OrdenVibracion,
    DiagnosticoPredictivo,
)
from .decorators import rol_requerido
from .forms import ItemChecklistForm


@rol_requerido('ADMIN', 'INGENIERO')
def dashboard_ingeniero(request):
    # Tus variables originales (ítems activos de checklist)
    items_vibracion = ItemChecklist.objects.filter(tipo='vibracion', activo=True).count()
    items_calibracion = ItemChecklist.objects.filter(tipo='calibracion', activo=True).count()

    # Métricas reales para las tarjetas KPI
    total_respuestas_checklist = RespuestaChecklist.objects.count()
    total_informes = RegistroInforme.objects.count()
    total_calibraciones = RegistroCalibracion.objects.count()
    total_ordenes_vibracion = OrdenVibracion.objects.count()
    total_diagnosticos = DiagnosticoPredictivo.objects.count()

    return render(request, 'panel_ingeniero/dashboard.html', {
        'items_vibracion': items_vibracion,
        'items_calibracion': items_calibracion,
        'total_respuestas_checklist': total_respuestas_checklist,
        'total_informes': total_informes,
        'total_calibraciones': total_calibraciones,
        'total_ordenes_vibracion': total_ordenes_vibracion,
        'total_diagnosticos': total_diagnosticos,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def items_lista(request):
    tipo = request.GET.get('tipo', '')
    qs = ItemChecklist.objects.all()
    if tipo:
        qs = qs.filter(tipo=tipo)
    return render(request, 'panel_ingeniero/items_lista.html', {
        'items': qs,
        'tipo': tipo,
    })


@rol_requerido('ADMIN', 'INGENIERO')
def item_crear(request):
    form = ItemChecklistForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Ítem de checklist creado.')
        return redirect('panel_ingeniero:items_lista')
    return render(request, 'panel_ingeniero/item_form.html', {
        'form': form,
        'titulo': 'Crear ítem de checklist',
    })


@rol_requerido('ADMIN', 'INGENIERO')
def item_editar(request, pk):
    item = get_object_or_404(ItemChecklist, pk=pk)
    form = ItemChecklistForm(request.POST or None, instance=item)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Ítem actualizado.')
        return redirect('panel_ingeniero:items_lista')
    return render(request, 'panel_ingeniero/item_form.html', {
        'form': form,
        'titulo': f'Editar ítem: {item.texto}',
    })


@rol_requerido('ADMIN', 'INGENIERO')
@require_POST
def item_eliminar(request, pk):
    item = get_object_or_404(ItemChecklist, pk=pk)
    item.delete()
    messages.success(request, 'Ítem eliminado.')
    return redirect('panel_ingeniero:items_lista')


@rol_requerido('ADMIN', 'INGENIERO')
def reportes_bi(request):
    # ⚠️ Si ya tenías tu propia lógica aquí, consérvala.
    # Esta es una versión base funcional que renderiza bi.html
    return render(request, 'panel_ingeniero/bi.html', {
        'items_vibracion': ItemChecklist.objects.filter(tipo='vibracion', activo=True).count(),
        'items_calibracion': ItemChecklist.objects.filter(tipo='calibracion', activo=True).count(),
        'total_calibraciones': RegistroCalibracion.objects.count(),
        'total_ordenes_vibracion': OrdenVibracion.objects.count(),
        'total_diagnosticos': DiagnosticoPredictivo.objects.count(),
        'total_informes': RegistroInforme.objects.count(),
        'total_respuestas_checklist': RespuestaChecklist.objects.count(),
    })
