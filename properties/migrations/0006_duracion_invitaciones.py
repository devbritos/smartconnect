from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('properties', '0005_vinculo_activo_unico')]
    operations = [
        migrations.AddField(model_name='terreno', name='duracion_invitacion_minutos', field=models.PositiveIntegerField(default=30)),
        migrations.AddConstraint(model_name='terreno', constraint=models.CheckConstraint(condition=models.Q(('duracion_invitacion_minutos__gte', 1), ('duracion_invitacion_minutos__lte', 1440)), name='terreno_duracion_1_1440'))
    ]
