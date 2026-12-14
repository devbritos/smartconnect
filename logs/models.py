from django.db import models

class RegistroAcceso(models.Model):
    class Resultado(models.TextChoices):
        PERMITIDO = 'PERMITIDO', 'Permitido'
        DENEGADO = 'DENEGADO', 'Denegado'

    persona = models.ForeignKey('users.Persona', on_delete=models.PROTECT)
    punto_acceso = models.ForeignKey('access_control.PuntosAcceso', on_delete=models.PROTECT)
    operador = models.ForeignKey(
        'users.Persona', on_delete=models.PROTECT, related_name='operaciones_acceso',
    )
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    resultado = models.CharField(max_length=10, choices=Resultado.choices, db_index=True)
    motivo = models.CharField(max_length=200)

    class Meta:
        ordering = ['-fecha', '-id']
