import access_control.models
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('access_control', '0003_invitaciones'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name='CredencialRFID', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)), ('uid', models.CharField(max_length=128, unique=True)), ('estado', models.BooleanField(default=True)), ('persona', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='tarjetas_rfid', to=settings.AUTH_USER_MODEL))], options={'abstract': False}),
        migrations.CreateModel(name='DispositivoLector', fields=[('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')), ('created_at', models.DateTimeField(auto_now_add=True)), ('updated_at', models.DateTimeField(auto_now=True)), ('nombre', models.CharField(max_length=100)), ('clave_hash', models.CharField(max_length=128)), ('estado', models.BooleanField(default=True)), ('acceso', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='lectores', to='access_control.puntosacceso'))], options={'abstract': False})
    ]
