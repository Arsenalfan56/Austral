from django.urls import path
from . import views_ingeniero

app_name = 'panel_ingeniero'

urlpatterns = [
    path('', views_ingeniero.dashboard_ingeniero, name='dashboard'),

    # Calibraciones
    path('calibraciones/', views_ingeniero.calibraciones_lista, name='calibraciones_lista'),
    path('calibraciones/nueva/', views_ingeniero.calibracion_form, name='calibracion_crear'),
    path('calibraciones/<int:pk>/editar/', views_ingeniero.calibracion_form, name='calibracion_editar'),

    # Órdenes de Vibración
    path('ordenes/', views_ingeniero.ordenes_lista, name='ordenes_lista'),
    path('ordenes/nueva/', views_ingeniero.orden_form, name='orden_crear'),
    path('ordenes/<int:pk>/editar/', views_ingeniero.orden_form, name='orden_editar'),

    # Diagnósticos Predictivos
    path('diagnosticos/', views_ingeniero.diagnosticos_lista, name='diagnosticos_lista'),
    path('diagnosticos/nuevo/', views_ingeniero.diagnostico_form, name='diagnostico_crear'),
    path('diagnosticos/<int:pk>/editar/', views_ingeniero.diagnostico_form, name='diagnostico_editar'),

    # Informes
    path('informes/', views_ingeniero.informes_lista, name='informes_lista'),
    path('informes/nuevo/', views_ingeniero.informe_form, name='informe_crear'),
    path('informes/<int:pk>/editar/', views_ingeniero.informe_form, name='informe_editar'),

    # BI
    path('bi/', views_ingeniero.reportes_bi, name='reportes_bi'),
]
