from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('logistica', '0029_rol_y_checklists'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfilusuario',
            name='estado_solicitud',
            field=models.CharField(
                choices=[
                    ('PENDIENTE', 'Pendiente de aprobación'),
                    ('APROBADO', 'Aprobado'),
                    ('RECHAZADO', 'Rechazado'),
                    ('DESACTIVADO', 'Desactivado'),
                ],
                default='APROBADO',
                max_length=20,
                verbose_name='Estado de la solicitud',
            ),
        ),
        migrations.AddField(
            model_name='perfilusuario',
            name='fecha_solicitud',
            field=models.DateTimeField(
                default=django.utils.timezone.now,
                verbose_name='Fecha de solicitud',
            ),
        ),
    ]
