from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password

from .models import Persona


class PersonaSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = Persona
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'rut', 'telefono', 'password']
        extra_kwargs = {'username': {'min_length': 3}, 'first_name': {'min_length': 3}, 'last_name': {'min_length': 3}}

    def validate(self, attrs):
        if 'password' in attrs:
            persona = Persona(**{
                campo: attrs.get(campo, getattr(self.instance, campo, ''))
                for campo in ['username', 'email', 'first_name', 'last_name']
            })
            validate_password(attrs['password'], user=persona)
        return attrs

    def create(self, validated_data):
        return Persona.objects.create_user(**validated_data)

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        instance = super().update(instance, validated_data)
        if password is not None:
            instance.set_password(password)
            instance.save(update_fields=['password', 'updated_at'])
        return instance
