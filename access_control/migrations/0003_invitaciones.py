import access_control.models
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('access_control', '0002_autorizacionacceso'), ('properties', '0005_vinculo_activo_unico'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='Invitacion', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)), ('nombre_invitado', models.CharField(max_length=150)), ('codigo_qr', models.CharField(default=access_control.models.generar_codigo, editable=False, max_length=64, unique=True)), ('emitida_en', models.DateTimeField(auto_now_add=True)), ('duracion_minutos', models.PositiveIntegerField()), ('vence_en', models.DateTimeField()), ('utilizada_en', models.DateTimeField(blank=True, null=True)), ('revocada_en', models.DateTimeField(blank=True, null=True)), ('acceso', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='invitaciones', to='access_control.puntosacceso')), ('solicitante', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='invitaciones', to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name='CambioDuracion', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('fecha', models.DateTimeField(auto_now_add=True)), ('anterior', models.PositiveIntegerField()), ('nueva', models.PositiveIntegerField()), ('actor', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)), ('terreno', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='cambios_duracion', to='properties.terreno')), ('invitacion', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='cambios_duracion', to='access_control.invitacion'))]),
        migrations.AddConstraint(model_name='invitacion', constraint=models.CheckConstraint(condition=models.Q(('duracion_minutos__gte', 1), ('duracion_minutos__lte', 1440)), name='invitacion_duracion_1_1440'))
    ]
