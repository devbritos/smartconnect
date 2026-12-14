from django.db import models
from core.models import BaseModel
from django.contrib.auth.models import AbstractUser
from users.models import Persona
from properties.models import Vivienda, Terreno
# Create your models here.


class PuntosAcceso(BaseModel):
    terreno = models.ForeignKey(Terreno, on_delete=models.CASCADE, related_name='puntos_acceso')
    nombre = models.CharField(max_length=100)
    tipo = models.CharField(max_length=100)
    estado = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class AutorizacionAcceso(BaseModel):
    persona = models.ForeignKey(Persona, on_delete=models.CASCADE, related_name='autorizaciones_acceso')
    punto_acceso = models.ForeignKey(PuntosAcceso, on_delete=models.CASCADE, related_name='autorizaciones_acceso')
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    estado = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fecha_fin__gt=models.F('fecha_inicio')),
                name='autorizacion_intervalo_valido',
            ),
        ]

    def __str__(self):
        return f"{self.persona} - {self.punto_acceso}"

