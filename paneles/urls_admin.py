from django.urls import path
from . import views_admin

app_name = 'panel_admin'

urlpatterns = [
    path('', views_admin.dashboard_admin, name='dashboard'),
    path('usuarios/', views_admin.usuarios_lista, name='usuarios_lista'),
    path('usuarios/crear/', views_admin.usuario_crear, name='usuario_crear'),
    path('usuarios/<int:pk>/editar/', views_admin.usuario_editar, name='usuario_editar'),
    path('usuarios/<int:pk>/toggle/', views_admin.usuario_toggle, name='usuario_toggle'),
    path('logs/', views_admin.logs_acceso, name='logs_acceso'),
    path('base-datos/', views_admin.gestion_bd, name='gestion_bd'),
    path('base-datos/backup/', views_admin.backup_bd, name='backup_bd'),
    path('base-datos/limpiar/', views_admin.limpiar_bd, name='limpiar_bd'),
]
