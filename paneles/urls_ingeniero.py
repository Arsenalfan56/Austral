from django.urls import path
from . import views_ingeniero

app_name = 'panel_ingeniero'

urlpatterns = [
    path('', views_ingeniero.dashboard_ingeniero, name='dashboard'),
    path('bi/', views_ingeniero.reportes_bi, name='reportes_bi'),
]
