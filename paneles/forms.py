# paneles/forms.py
from django import forms
from django.contrib.auth.models import User, Group
from logistica.models import PerfilUsuario, ItemChecklist


ROLES = getattr(PerfilUsuario, 'ROL_CHOICES', [
    ('ADMIN', 'Administrador'),
    ('INGENIERO', 'Ingeniero'),
    ('TECNICO', 'Técnico'),
])

GRUPOS_POR_ROL = {
    'ADMIN': 'Administradores',
    'INGENIERO': 'Ingenieros',
    'TECNICO': 'Tecnicos',
}


def _asignar_grupo(user, rol):
    nombre = GRUPOS_POR_ROL.get(rol)
    if nombre:
        grupo, _ = Group.objects.get_or_create(name=nombre)
        user.groups.set([grupo])


class UsuarioCrearForm(forms.Form):
    username = forms.CharField(max_length=150)
    email = forms.EmailField(required=False)
    nombre_completo = forms.CharField(max_length=150, required=False)
    telefono = forms.CharField(max_length=20, required=False)
    rol = forms.ChoiceField(choices=ROLES)
    password1 = forms.CharField(widget=forms.PasswordInput, label='Contraseña')
    password2 = forms.CharField(widget=forms.PasswordInput, label='Confirmar contraseña')
    is_active = forms.BooleanField(required=False, initial=True)

    def clean(self):
        cleaned = super().clean()
        if cleaned.get('password1') != cleaned.get('password2'):
            raise forms.ValidationError('Las contraseñas no coinciden.')
        return cleaned

    def save(self):
        rol = self.cleaned_data['rol']
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=self.cleaned_data['email'],
            password=self.cleaned_data['password1'],
            first_name=self.cleaned_data['nombre_completo'],
            is_active=self.cleaned_data['is_active'],
            is_staff=(rol in ('ADMIN', 'TECNICO')),
        )
        perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
        perfil.rol = rol
        if hasattr(perfil, 'telefono'):
            perfil.telefono = self.cleaned_data['telefono']
        if hasattr(perfil, 'nombre_completo'):
            perfil.nombre_completo = self.cleaned_data['nombre_completo']
        perfil.save()
        _asignar_grupo(user, rol)
        return user


class UsuarioEditarForm(forms.ModelForm):
    rol = forms.ChoiceField(choices=ROLES)
    telefono = forms.CharField(max_length=20, required=False)
    nombre_completo = forms.CharField(max_length=150, required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'is_active']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        perfil = getattr(self.instance, 'perfil', None)
        if perfil:
            self.fields['rol'].initial = getattr(perfil, 'rol', 'TECNICO')
            if hasattr(perfil, 'telefono'):
                self.fields['telefono'].initial = perfil.telefono
            if hasattr(perfil, 'nombre_completo'):
                self.fields['nombre_completo'].initial = perfil.nombre_completo

    def save(self, commit=True):
        user = super().save(commit=commit)
        rol = self.cleaned_data['rol']
        perfil, _ = PerfilUsuario.objects.get_or_create(user=user)
        perfil.rol = rol
        if hasattr(perfil, 'telefono'):
            perfil.telefono = self.cleaned_data['telefono']
        if hasattr(perfil, 'nombre_completo'):
            perfil.nombre_completo = self.cleaned_data['nombre_completo']
        perfil.save()
        user.is_staff = (rol in ('ADMIN', 'TECNICO'))
        if commit:
            user.save(update_fields=['is_staff'])
        _asignar_grupo(user, rol)
        return user


class ItemChecklistForm(forms.ModelForm):
    class Meta:
        model = ItemChecklist
        fields = ['tipo', 'texto', 'orden', 'activo', 'obligatorio']
        widgets = {
            'texto': forms.TextInput(attrs={'placeholder': 'Ej: ¿Se verificó la presión?'}),
            'orden': forms.NumberInput(attrs={'min': 0}),
        }
