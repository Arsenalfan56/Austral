from django.contrib.auth.models import User
from django.db import models


class RegistroAcceso(models.Model):
    ACCIONES = [
        ('LOGIN', 'Inicio de sesión'),
        ('LOGOUT', 'Cierre de sesión'),
        ('LOGIN_FALLIDO', 'Intento fallido'),
    ]

    usuario = models.ForeignKey(
        User, null=True, blank=True,
        on_delete=models.SET_NULL, related_name='accesos'
    )
    username_intentado = models.CharField(max_length=150, blank=True, null=True)
    accion = models.CharField(max_length=20, choices=ACCIONES)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True, null=True)
    fecha = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-fecha']
        verbose_name = "Registro de Acceso"
        verbose_name_plural = "Registros de Acceso"

    def __str__(self):
        u = self.usuario.username if self.usuario else (self.username_intentado or "Desconocido")
        return f"{u} - {self.get_accion_display()}"
