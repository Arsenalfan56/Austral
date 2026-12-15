from functools import wraps
from django.core.exceptions import PermissionDenied


def rol_requerido(*roles_permitidos):
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            if not request.user.is_authenticated:
                raise PermissionDenied

            perfil = getattr(request.user, 'perfil', None)
            rol = getattr(perfil, 'rol', None)

            if request.user.is_superuser or rol in roles_permitidos:
                return view_func(request, *args, **kwargs)

            raise PermissionDenied
        return _wrapped
    return decorator
