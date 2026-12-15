# create_superuser.py
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'erp_austral.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from logistica.models import PerfilUsuario

User = get_user_model()

# ==========================================
# 1. SUPERUSUARIO / ADMIN (ruben)
# ==========================================
username = os.environ.get('DJANGO_SUPERUSER_USERNAME', 'ruben')
password = os.environ.get('DJANGO_SUPERUSER_PASSWORD', 'ruben123')
email = os.environ.get('DJANGO_SUPERUSER_EMAIL', 'ruben@example.com')

user, created = User.objects.get_or_create(username=username, defaults={'email': email})
user.is_staff = True
user.is_superuser = True
user.is_active = True
user.set_password(password)
user.save()

perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
perfil.rol = 'ADMIN'
if not perfil.nombre_completo:
    perfil.nombre_completo = 'Administrador'
perfil.save()

# ==========================================
# 2. GRUPO TECNICOS (acceso operativo en /admin/)
# ==========================================
grupo_tecnicos, _ = Group.objects.get_or_create(name='Tecnicos')

modelos_tecnicos = {
    'equipo': ['view', 'add', 'change'],
    'registrocalibracion': ['view', 'add', 'change'],
    'ordenvibracion': ['view', 'add', 'change'],
    'diagnosticopredictivo': ['view', 'add', 'change'],
    'registroinforme': ['view', 'add', 'change'],
    'respuestachecklist': ['view', 'add', 'change'],
    'itemchecklist': ['view'],
}

permisos_tecnicos = []
for modelo, acciones in modelos_tecnicos.items():
    for accion in acciones:
        codename = f"{accion}_{modelo}"
        try:
            perm = Permission.objects.get(codename=codename)
            permisos_tecnicos.append(perm)
        except Permission.DoesNotExist:
            pass

grupo_tecnicos.permissions.set(permisos_tecnicos)

# Asegura que los usuarios con rol TECNICO tengan is_staff=True y pertenezcan al grupo
for perfil_tec in PerfilUsuario.objects.filter(rol='TECNICO'):
    u = perfil_tec.user
    if not u.is_staff:
        u.is_staff = True
        u.save(update_fields=['is_staff'])
    u.groups.add(grupo_tecnicos)

# ==========================================
# 3. GRUPO INGENIEROS (solo por consistencia)
# ==========================================
Group.objects.get_or_create(name='Ingenieros')
Group.objects.get_or_create(name='Administradores')

print(f"Listo: superusuario '{username}' (ADMIN) y permisos de 'Tecnicos' configurados.")
