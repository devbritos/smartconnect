from django.db import models

class RegistroAcceso(models.Model):
    class Resultado(models.TextChoices):
        PERMITIDO = 'PERMITIDO', 'Permitido'
        DENEGADO = 'DENEGADO', 'Denegado'

    persona = models.ForeignKey('users.Persona', on_delete=models.PROTECT, null=True, blank=True)
    punto_acceso = models.ForeignKey('access_control.PuntosAcceso', on_delete=models.PROTECT)
    operador = models.ForeignKey(
        'users.Persona', on_delete=models.PROTECT, related_name='operaciones_acceso', null=True, blank=True,
    )
    fecha = models.DateTimeField(auto_now_add=True, db_index=True)
    resultado = models.CharField(max_length=10, choices=Resultado.choices, db_index=True)
    motivo = models.CharField(max_length=200)
    medio = models.CharField(max_length=5, choices=[('movil', 'Móvil'), ('uid', 'UID'), ('qr', 'QR')], default='movil')
    invitacion = models.ForeignKey('access_control.Invitacion', on_delete=models.PROTECT, null=True, blank=True)
    nombre_invitado = models.CharField(max_length=150, blank=True)
    solicitante = models.ForeignKey('users.Persona', on_delete=models.PROTECT, null=True, blank=True, related_name='intentos_invitados')

    class Meta:
        ordering = ['-fecha', '-id']
