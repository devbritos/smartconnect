from rest_framework import serializers

from .models import RegistroAcceso


class RegistroAccesoSerializer(serializers.ModelSerializer):
    acceso = serializers.IntegerField(source='punto_acceso_id', read_only=True)
    class Meta:
        model = RegistroAcceso
        fields = ['id', 'persona', 'acceso', 'fecha', 'medio', 'resultado', 'motivo',
                  'invitacion', 'nombre_invitado', 'solicitante']
        read_only_fields = fields


class FiltrosHistorialSerializer(serializers.Serializer):
    persona = serializers.IntegerField(min_value=1, required=False)
    acceso = serializers.IntegerField(min_value=1, required=False)
    terreno = serializers.IntegerField(min_value=1, required=False)
    resultado = serializers.CharField(required=False)
    desde = serializers.DateTimeField(required=False)
    hasta = serializers.DateTimeField(required=False)

    def validate_resultado(self, value):
        value = value.upper()
        if value not in RegistroAcceso.Resultado.values:
            raise serializers.ValidationError('Usa permitido o denegado.')
        return value

    def validate(self, attrs):
        if 'desde' in attrs and 'hasta' in attrs and attrs['desde'] > attrs['hasta']:
            raise serializers.ValidationError('Desde debe ser anterior o igual a hasta.')
        return attrs


class CrearIntentoSerializer(serializers.Serializer):
    acceso = serializers.IntegerField(min_value=1)

    def to_internal_value(self, data):
        if hasattr(data, 'keys'):
            extras = set(data.keys()) - {'acceso'}
            if extras:
                raise serializers.ValidationError({
                    campo: 'Este campo lo determina el servidor.' for campo in sorted(extras)
                })
        return super().to_internal_value(data)
