from django.urls import path
from . import views_ingeniero

app_name = 'panel_ingeniero'

urlpatterns = [
    path('', views_ingeniero.dashboard_ingeniero, name='dashboard'),
    path('calibraciones/', views_ingeniero.calibraciones_lista, name='calibraciones_lista'),
    path('ordenes/', views_ingeniero.ordenes_lista, name='ordenes_lista'),
    path('diagnosticos/', views_ingeniero.diagnosticos_lista, name='diagnosticos_lista'),
    path('informes/', views_ingeniero.informes_lista, name='informes_lista'),
    path('bi/', views_ingeniero.reportes_bi, name='reportes_bi'),
]
