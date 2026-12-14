from datetime import datetime, time
from zoneinfo import ZoneInfo

from rest_framework import serializers

from .models import AutorizacionAcceso, PuntosAcceso


class PuntoAccesoSerializer(serializers.ModelSerializer):
    """Datos de un punto de acceso y del terreno al que pertenece."""
    nombre = serializers.CharField(min_length=3, max_length=100)

    class Meta:
        model = PuntosAcceso
        fields = ['id', 'terreno', 'nombre', 'tipo', 'estado']


class FechaAutorizacionField(serializers.DateField):
    """Expone días y conserva los límites horarios en la base existente."""
    zona = ZoneInfo('America/Santiago')

    def __init__(self, *, fin_del_dia=False, **kwargs):
        self.fin_del_dia = fin_del_dia
        super().__init__(input_formats=['%Y-%m-%d'], format='%Y-%m-%d', **kwargs)

    def to_internal_value(self, data):
        dia = super().to_internal_value(data)
        hora = time.max if self.fin_del_dia else time.min
        return datetime.combine(dia, hora, tzinfo=self.zona)

    def to_representation(self, value):
        if isinstance(value, datetime):
            value = value.astimezone(self.zona).date()
        return super().to_representation(value)


class AutorizacionAccesoSerializer(serializers.ModelSerializer):
    fecha_inicio = FechaAutorizacionField(help_text='Primer día autorizado: AAAA-MM-DD.')
    fecha_fin = FechaAutorizacionField(fin_del_dia=True, help_text='Último día autorizado, inclusive: AAAA-MM-DD.')
    class Meta:
        model = AutorizacionAcceso
        fields = ['id', 'persona', 'punto_acceso', 'fecha_inicio', 'fecha_fin', 'estado']

    def validate(self, attrs):
        inicio = attrs.get('fecha_inicio', getattr(self.instance, 'fecha_inicio', None))
        fin = attrs.get('fecha_fin', getattr(self.instance, 'fecha_fin', None))
        if inicio and fin and fin <= inicio:
            raise serializers.ValidationError({'fecha_fin': 'Debe ser igual o posterior al día de inicio.'})
        return attrs


