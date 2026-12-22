from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect
from django.urls import reverse


class LoginPorRolView(LoginView):
    template_name = 'login.html'

    def get_success_url(self):
        url = self.get_redirect_url()
        return url or reverse('redirigir_por_rol')


@login_required
def redirigir_por_rol(request):
    user = request.user
    perfil = getattr(user, 'perfil', None)
    rol = getattr(perfil, 'rol', None)

    if user.is_superuser or rol == 'ADMIN':
        return redirect('panel_admin:dashboard')
    if rol == 'INGENIERO':
        return redirect('panel_ingeniero:dashboard')
    return redirect('admin:index')
