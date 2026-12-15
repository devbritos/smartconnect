from django.conf import settings
from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('properties', '0004_trabajadorterreno')]
    operations = [
        migrations.RemoveConstraint(model_name='personavivienda', name='persona_vivienda_activa_unica'),
        migrations.AddField(model_name='personavivienda', name='vinculo_activo', field=models.GeneratedField(db_persist=True, expression=models.Case(models.When(estado=True, then=models.Value(1)), default=models.Value(None), output_field=models.IntegerField()), null=True, output_field=models.IntegerField())),
        migrations.AddConstraint(model_name='personavivienda', constraint=models.UniqueConstraint(fields=('persona', 'vivienda', 'vinculo_activo'), name='persona_vivienda_activa_unica'))
    ]
