import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('logs', '0002_medio_identidad_opcional'), ('access_control', '0003_invitaciones'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='registroacceso', name='invitacion', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='access_control.invitacion')),
        migrations.AddField(model_name='registroacceso', name='nombre_invitado', field=models.CharField(blank=True, max_length=150)),
        migrations.AddField(model_name='registroacceso', name='solicitante', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='intentos_invitados', to=settings.AUTH_USER_MODEL))
    ]
