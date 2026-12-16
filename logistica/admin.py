# logistica/admin.py
from django.utils.safestring import mark_safe
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils.html import format_html

from .models import (
    Equipo, PerfilUsuario, RegistroCalibracion,
    OrdenVibracion, DiagnosticoPredictivo, RegistroInforme,
    RespuestaChecklist
    # ItemChecklist eliminado para que no aparezca en el panel
)

from .forms import (
    DiagnosticoPredictivoForm, RegistroInformeForm,
    RegistroCalibracionForm, OrdenVibracionForm
)


# ==========================================================
# ORDEN PERSONALIZADO DEL PANEL DE CONTROL (LOGISTICA)
# ==========================================================
_original_get_app_list = admin.site.get_app_list

def custom_get_app_list(request, app_label=None):
    app_list = _original_get_app_list(request, app_label)

    # Orden deseado de arriba a abajo
    orden_logistica = [
        "RegistroCalibracion",    # Registro de Calibraciones
        "OrdenVibracion",         # Órdenes de Vibración
        "DiagnosticoPredictivo",  # Diagnósticos Predictivos
        "RegistroInforme",        # Registros de Informes
        "RespuestaChecklist",     # Respuestas de Checklist
    ]

    modelos_excluidos = {
        "ItemChecklist",          # Eliminar Ítems de Checklist
    }

    for app in app_list:
        if app.get("app_label") == "logistica":
            # 1. Filtrar modelos eliminados
            app["models"] = [
                m for m in app["models"]
                if m.get("object_name") not in modelos_excluidos
            ]

            # 2. Ordenar según la lista personalizada
            def clave_orden(model):
                nombre = model.get("object_name")
                if nombre in orden_logistica:
                    return orden_logistica.index(nombre)
                return 999  # Cualquier otro modelo va al final

            app["models"].sort(key=clave_orden)

    return app_list

admin.site.get_app_list = custom_get_app_list


# ==========================================================
# USUARIOS Y PERFILES
# ==========================================================
class PerfilUsuarioInline(admin.StackedInline):
    model = PerfilUsuario
    can_delete = False
    verbose_name_plural = 'Información de Perfil (Rol / Foto)'
    fields = ('rol', 'foto', 'telefono', 'nombre_completo')


class UserAdmin(BaseUserAdmin):
    inlines = (PerfilUsuarioInline,)
    list_display = list(BaseUserAdmin.list_display) + ['ver_rol', 'ver_foto']

    def ver_rol(self, obj):
        if hasattr(obj, 'perfil'):
            return obj.perfil.get_rol_display()
        return "Sin perfil"
    ver_rol.short_description = "Rol"

    def ver_foto(self, obj):
        if hasattr(obj, 'perfil') and obj.perfil.foto:
            return format_html(
                '<img src="{}" width="40" height="40" style="border-radius:50%;" />',
                obj.perfil.foto.url
            )
        return "Sin foto"
    ver_foto.short_description = "Foto"


admin.site.unregister(User)
admin.site.register(User, UserAdmin)


# ==========================================================
# 1. REGISTRO DE CALIBRACIONES
# ==========================================================
@admin.register(RegistroCalibracion)
class RegistroCalibracionAdmin(admin.ModelAdmin):
    form = RegistroCalibracionForm
    list_display = (
        'equipo', 'codigo_orden', 'cliente',
        'tiene_precision', 'tiene_confiabilidad',
        'cumple_estandares', 'es_efectiva'
    )
    list_editable = ('tiene_precision', 'tiene_confiabilidad', 'cumple_estandares')
    list_filter = ('es_efectiva', 'cliente')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if hasattr(form, 'save_respuestas'):
            form.save_respuestas(obj)

    def changelist_view(self, request, extra_context=None):
        total = RegistroCalibracion.objects.count()
        efectivas = RegistroCalibracion.objects.filter(es_efectiva=True).count()
        no_efectivas = RegistroCalibracion.objects.filter(es_efectiva=False).count()

        if total > 0:
            porcentaje = round((efectivas / total) * 100, 2)
        else:
            porcentaje = 0

        mensaje = mark_safe(
            f'<div style="background-color: #f0f8ff; padding: 10px; border: 1px solid #ccc; margin-bottom: 10px;">'
            f'<strong>Resumen Automático (Fase I):</strong><br>'
            f'Total de calibraciones registradas: <strong>{total}</strong><br>'
            f'Calibraciones Efectivas: <strong style="color: green;">{efectivas}</strong><br>'
            f'Calibraciones No Efectivas: <strong style="color: red;">{no_efectivas}</strong><br>'
            f'Porcentaje de efectividad actual: <strong>{porcentaje}%</strong>'
            f'</div>'
        )

        extra_context = extra_context or {}
        extra_context['resumen_automatico'] = mensaje
        return super().changelist_view(request, extra_context=extra_context)


# ==========================================================
# 2. ÓRDENES DE VIBRACIÓN
# ==========================================================
@admin.register(OrdenVibracion)
class OrdenVibracionAdmin(admin.ModelAdmin):
    form = OrdenVibracionForm
    list_display = (
        'equipo',
        'codigo_orden',
        'cliente',
        'diagnostico_completo',
        'cumple_estandares',
        'registro_estructurado',
        'es_efectiva'
    )
    list_editable = ('diagnostico_completo', 'cumple_estandares', 'registro_estructurado')
    list_filter = ('es_efectiva', 'cliente')

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if hasattr(form, 'save_respuestas'):
            form.save_respuestas(obj)

    def changelist_view(self, request, extra_context=None):
        total = OrdenVibracion.objects.count()
        efectivas = OrdenVibracion.objects.filter(es_efectiva=True).count()
        no_efectivas = OrdenVibracion.objects.filter(es_efectiva=False).count()

        if total > 0:
            porcentaje = round((efectivas / total) * 100, 2)
        else:
            porcentaje = 0

        mensaje = mark_safe(
            f'<div style="background-color: #fff8e1; padding: 10px; border: 1px solid #ffc107; margin-bottom: 10px;">'
            f'<strong>Resumen Automático (Fase II - Órdenes de Vibración):</strong><br>'
            f'Total de órdenes registradas: <strong>{total}</strong><br>'
            f'Órdenes Efectivas (cumplen los 3 indicadores): <strong style="color: green;">{efectivas}</strong><br>'
            f'Órdenes No Efectivas: <strong style="color: red;">{no_efectivas}</strong><br>'
            f'Porcentaje de efectividad actual: <strong>{porcentaje}%</strong> '
            f'(Criterio esperado: 95%)'
            f'</div>'
        )

        extra_context = extra_context or {}
        extra_context['resumen_automatico'] = mensaje
        return super().changelist_view(request, extra_context=extra_context)


# ==========================================================
# 3. DIAGNÓSTICOS PREDICTIVOS
# ==========================================================
@admin.register(DiagnosticoPredictivo)
class DiagnosticoPredictivoAdmin(admin.ModelAdmin):
    form = DiagnosticoPredictivoForm
    list_display = (
        'codigo_orden', 'equipo', 'cliente', 'servicio',
        'fecha_inicio', 'fecha_fin', 'tiempo_total_minutos'
    )
    list_filter = ('cliente', 'servicio', 'fecha_inicio')
    search_fields = ('equipo', 'cliente', 'codigo_orden')
    readonly_fields = ('tiempo_total_minutos',)
    date_hierarchy = 'fecha_inicio'


# ==========================================================
# 4. REGISTROS DE INFORMES (TIEMPO DE INFORME)
# ==========================================================
@admin.register(RegistroInforme)
class RegistroInformeAdmin(admin.ModelAdmin):
    form = RegistroInformeForm

    list_display = (
        'codigo_orden',
        'titulo',
        'equipo',
        'cliente',
        'servicio',
        'fecha_inicio_display',
        'fecha_fin_display',
        'tiempo_generacion_horas'
    )
    list_filter = ('cliente', 'servicio', 'hora_inicio')
    search_fields = ('titulo', 'equipo', 'cliente', 'codigo_orden')

    readonly_fields = ('tiempo_generacion_horas', 'titulo')

    date_hierarchy = 'hora_inicio'

    def fecha_inicio_display(self, obj):
        return obj.hora_inicio
    fecha_inicio_display.short_description = "Fecha y Hora Inicio"

    def fecha_fin_display(self, obj):
        return obj.hora_fin
    fecha_fin_display.short_description = "Fecha y Hora Fin"


# ==========================================================
# 5. RESPUESTAS DE CHECKLIST (SE CONSERVA)
# ==========================================================
@admin.register(RespuestaChecklist)
class RespuestaChecklistAdmin(admin.ModelAdmin):
    list_display = ('id', '__str__')
    search_fields = ('id',)
