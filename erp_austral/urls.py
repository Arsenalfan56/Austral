# erp_austral/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views

# Importamos nuestras vistas de login y redirección por rol
from paneles.views import LoginPorRolView, redirigir_por_rol

urlpatterns = [
    # 1. La raíz del sitio nos manda directo a NUESTRO login personalizado
    path('', RedirectView.as_view(url='/login/', permanent=False)),
    
    # 2. Nuestro Login, Logout y redirección por rol
    path('login/', LoginPorRolView.as_view(), name='login'),
    path('post-login/', redirigir_por_rol, name='redirigir_por_rol'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # 3. Password reset (lo dejamos por si acaso lo usas)
    path('password_reset/', auth_views.PasswordResetView.as_view(), name='password_reset'),
    path('password_reset/done/', auth_views.PasswordResetDoneView.as_view(), name='password_reset_done'),
    path('reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('reset/done/', auth_views.PasswordResetCompleteView.as_view(), name='password_reset_complete'),
    
    # 4. El admin de Django normal
    path('admin/', admin.site.urls),
    
    # 5. Paneles nuevos por rol (Administrador e Ingeniero)
    path('panel-admin/', include('paneles.urls_admin')),
    path('panel-ingeniero/', include('paneles.urls_ingeniero')),
    
    # 6. Tus aplicaciones existentes
    path('bi/', include('bi.urls')),
    path('logistica/', include('logistica.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# ===== TÍTULOS DEL ADMIN =====
admin.site.site_header = "Austral V&T ERP"
admin.site.site_title = "Austral V&T ERP"
admin.site.index_title = "Panel de control"
