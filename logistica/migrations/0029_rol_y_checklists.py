from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('logistica', '0028_add_fecha_registro'),
    ]

    operations = [
        migrations.AddField(
            model_name='perfilusuario',
            name='rol',
            field=models.CharField(
                choices=[('ADMIN', 'Administrador'), ('INGENIERO', 'Ingeniero'), ('TECNICO', 'Técnico')],
                default='TECNICO',
                max_length=20,
                verbose_name='Rol'
            ),
        ),
        migrations.CreateModel(
            name='ItemChecklist',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo', models.CharField(choices=[('vibracion', 'Orden de Vibración'), ('calibracion', 'Registro de Calibración')], max_length=20, verbose_name='Tipo de checklist')),
                ('texto', models.CharField(max_length=255, verbose_name='Ítem del checklist')),
                ('orden', models.PositiveIntegerField(default=0, verbose_name='Orden')),
                ('activo', models.BooleanField(default=True, verbose_name='Activo')),
                ('obligatorio', models.BooleanField(default=True, verbose_name='Obligatorio')),
            ],
            options={
                'verbose_name': 'Ítem de Checklist',
                'verbose_name_plural': 'Ítems de Checklist',
                'ordering': ['tipo', 'orden', 'id'],
            },
        ),
        migrations.CreateModel(
            name='RespuestaChecklist',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('cumplido', models.BooleanField(default=False)),
                ('observacion', models.TextField(blank=True, null=True)),
                ('fecha_registro', models.DateTimeField(auto_now_add=True)),
                ('item', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='respuestas', to='logistica.itemchecklist')),
                ('orden_vibracion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='respuestas_checklist', to='logistica.ordenvibracion')),
                ('registro_calibracion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='respuestas_checklist', to='logistica.registrocalibracion')),
            ],
            options={
                'verbose_name': 'Respuesta de Checklist',
                'verbose_name_plural': 'Respuestas de Checklist',
            },
        ),
        migrations.AddConstraint(
            model_name='respuestachecklist',
            constraint=models.CheckConstraint(
                condition=(
                    models.Q(orden_vibracion__isnull=False, registro_calibracion__isnull=True) |
                    models.Q(orden_vibracion__isnull=True, registro_calibracion__isnull=False)
                ),
                name='respuesta_checklist_un_solo_destino'
            ),
        ),
    ]
