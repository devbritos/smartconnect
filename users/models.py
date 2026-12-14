from django.db import models
from core.models import BaseModel
from django.contrib.auth.models import AbstractUser
# Create your models here.
class Persona(AbstractUser, BaseModel):
    creada_por = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='personas_creadas')
    REQUIRED_FIELDS = ['email', 'rut']

    rut = models.CharField(max_length=12, unique=True)
    email = models.EmailField(unique=True)
    telefono = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        return self.get_full_name() or self.username


class Credencial(BaseModel):
    TIPO_ADMINISTRADOR = 'ADMINISTRADOR'

    persona = models.OneToOneField(Persona, on_delete=models.CASCADE, related_name='credencial')
    tipo = models.CharField(max_length=50)
    estado = models.BooleanField(default=True)
    def __str__(self):
        return f'{self.persona} - {self.tipo}'








