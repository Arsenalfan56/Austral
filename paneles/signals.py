from django.contrib.auth.signals import (
    user_logged_in, user_logged_out, user_login_failed
)
from django.dispatch import receiver
from .models import RegistroAcceso


def _obtener_ip(request):
    if not request:
        return None
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    if xff:
        return xff.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR')


@receiver(user_logged_in)
def registrar_login(sender, request, user, **kwargs):
    RegistroAcceso.objects.create(
        usuario=user,
        accion='LOGIN',
        ip=_obtener_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
    )


@receiver(user_logged_out)
def registrar_logout(sender, request, user, **kwargs):
    if user:
        RegistroAcceso.objects.create(
            usuario=user,
            accion='LOGOUT',
            ip=_obtener_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
        )


@receiver(user_login_failed)
def registrar_login_fallido(sender, credentials, request, **kwargs):
    RegistroAcceso.objects.create(
        username_intentado=credentials.get('username', ''),
        accion='LOGIN_FALLIDO',
        ip=_obtener_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', '') if request else '',
    )
