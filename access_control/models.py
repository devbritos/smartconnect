from django.db import models
from core.models import BaseModel
from django.contrib.auth.models import AbstractUser
from users.models import Persona
from properties.models import Vivienda, Terreno
import secrets
from django.conf import settings


def generar_codigo():
    return secrets.token_urlsafe(32)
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


class CredencialRFID(BaseModel):
    persona = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='tarjetas_rfid')
    uid = models.CharField(max_length=128, unique=True)
    estado = models.BooleanField(default=True)


class DispositivoLector(BaseModel):
    nombre = models.CharField(max_length=100)
    acceso = models.ForeignKey(PuntosAcceso, on_delete=models.PROTECT, related_name='lectores')
    clave_hash = models.CharField(max_length=128)
    estado = models.BooleanField(default=True)


class Invitacion(BaseModel):
    solicitante = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='invitaciones')
    nombre_invitado = models.CharField(max_length=150)
    acceso = models.ForeignKey(PuntosAcceso, on_delete=models.PROTECT, related_name='invitaciones')
    codigo_qr = models.CharField(max_length=64, unique=True, default=generar_codigo, editable=False)
    emitida_en = models.DateTimeField(auto_now_add=True)
    duracion_minutos = models.PositiveIntegerField()
    vence_en = models.DateTimeField()
    utilizada_en = models.DateTimeField(null=True, blank=True)
    revocada_en = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=models.Q(duracion_minutos__gte=1, duracion_minutos__lte=1440),
            name='invitacion_duracion_1_1440',
        )]

    @property
    def estado(self):
        from django.utils import timezone
        if self.utilizada_en:
            return 'utilizada'
        if self.revocada_en:
            return 'revocada'
        return 'vencida' if self.vence_en <= timezone.now() else 'vigente'


class CambioDuracion(models.Model):
    terreno = models.ForeignKey(Terreno, on_delete=models.PROTECT, related_name='cambios_duracion')
    invitacion = models.ForeignKey(Invitacion, on_delete=models.PROTECT, null=True, blank=True, related_name='cambios_duracion')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)
    anterior = models.PositiveIntegerField()
    nueva = models.PositiveIntegerField()

