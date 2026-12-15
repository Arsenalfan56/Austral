from django.urls import path
from . import views_ingeniero

app_name = 'panel_ingeniero'

urlpatterns = [
    path('', views_ingeniero.dashboard_ingeniero, name='dashboard'),
    path('checklists/', views_ingeniero.items_lista, name='items_lista'),
    path('checklists/crear/', views_ingeniero.item_crear, name='item_crear'),
    path('checklists/<int:pk>/editar/', views_ingeniero.item_editar, name='item_editar'),
    path('checklists/<int:pk>/eliminar/', views_ingeniero.item_eliminar, name='item_eliminar'),
    path('bi/', views_ingeniero.reportes_bi, name='reportes_bi'),
]
