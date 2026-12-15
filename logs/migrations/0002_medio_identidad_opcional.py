import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('logs', '0001_initial'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.AddField(model_name='registroacceso', name='medio', field=models.CharField(choices=[('movil', 'Móvil'), ('uid', 'UID'), ('qr', 'QR')], default='movil', max_length=5)),
        migrations.AlterField(model_name='registroacceso', name='operador', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='operaciones_acceso', to=settings.AUTH_USER_MODEL)),
        migrations.AlterField(model_name='registroacceso', name='persona', field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL))
    ]
