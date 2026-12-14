from rest_framework import serializers
from .models import Terreno, Vivienda, PersonaVivienda


class TerrenoSerializer(serializers.ModelSerializer):

    class Meta:
        model = Terreno
        fields = [
            'id',
            'nombre',
            'ubicacion',
            'administrador',
        ]


class ViviendaSerializer(serializers.ModelSerializer):
    """Datos de una vivienda y del terreno al que pertenece."""

    class Meta:
        model = Vivienda
        fields = [
            'id',
            'terreno',
            'nombre',
            'numero',
            'tipo',
            'estado'
        ]


class AsignarPersonaSerializer(serializers.ModelSerializer):

    class Meta:
        model = PersonaVivienda
        fields = ['persona', 'rol']

    def validate_persona(self, value):
        if not value.is_active:
            raise serializers.ValidationError('La persona debe estar activa.')
        return value

    def validate_rol(self, value):

        roles_permitidos = [
            'PROPIETARIO',
            'ARRENDATARIO',
            'CONVIVIENTE'
        ]

        if value not in roles_permitidos:
            raise serializers.ValidationError(
                "El rol solicitado no está permitido."
            )

        return value
