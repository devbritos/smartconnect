from django.db import models
from django.conf import settings
from core.models import BaseModel
from django.contrib.auth.models import AbstractUser
# Create your models here.

class Terreno(BaseModel):
    duracion_invitacion_minutos = models.PositiveIntegerField(default=30)
    nombre = models.CharField(max_length=100)
    ubicacion = models.CharField(max_length=200)
    estado = models.BooleanField(default=True)

    administrador = models.ForeignKey('users.Persona',
     on_delete=models.PROTECT, 
     related_name='terrenos_administrados')

    class Meta:
        constraints = [models.CheckConstraint(
            condition=models.Q(duracion_invitacion_minutos__gte=1, duracion_invitacion_minutos__lte=1440),
            name='terreno_duracion_1_1440',
        )]

    
    def __str__(self):
        return self.nombre


class Vivienda(BaseModel):
    terreno = models.ForeignKey(Terreno, on_delete=models.CASCADE, related_name='viviendas')
    nombre = models.CharField(max_length=100)
    numero= models.CharField(max_length=200)
    tipo = models.CharField(max_length=100)
    estado = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class PersonaVivienda(BaseModel):
    class Rol(models.TextChoices):
        PROPIETARIO_ADMINISTRADOR = 'PROPIETARIO_ADMINISTRADOR', 'Propietario administrador'
        PROPIETARIO = 'PROPIETARIO', 'Propietario'
        ARRENDATARIO = 'ARRENDATARIO', 'Arrendatario'
        CONVIVIENTE = 'CONVIVIENTE', 'Conviviente'

    persona = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='vinculos_vivienda',
    )
    vivienda = models.ForeignKey(
        Vivienda, on_delete=models.CASCADE, related_name='personas_vinculadas',
    )
    rol = models.CharField(max_length=30, choices=Rol.choices)
    estado = models.BooleanField(default=True)

    vinculo_activo = models.GeneratedField(
        expression=models.Case(
            models.When(estado=True, then=models.Value(1)),
            default=models.Value(None),
            output_field=models.IntegerField(),
        ),
        output_field=models.IntegerField(),
        db_persist=True,
        null=True,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['persona', 'vivienda', 'vinculo_activo'],
                name='persona_vivienda_activa_unica',
            ),
        ]

    def __str__(self):
        return f'{self.persona} - {self.vivienda} ({self.get_rol_display()})'


class TrabajadorTerreno(BaseModel):
    terreno = models.ForeignKey(Terreno, on_delete=models.CASCADE, related_name='trabajadores')
    persona = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='vinculos_trabajo')
    fecha_inicio = models.DateTimeField()
    fecha_fin = models.DateTimeField()
    cargo = models.CharField(max_length=100)
    estado = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(fecha_fin__gt=models.F('fecha_inicio')),
                name='trabajador_intervalo_valido',
            ),
        ]

    def __str__(self):
        return f"{self.persona} - {self.terreno}"






