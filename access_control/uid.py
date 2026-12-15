from rest_framework import serializers
from rest_framework.views import APIView
from rest_framework.permissions import BasePermission
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from .device_auth import AutenticacionLector
from .models import CredencialRFID
from .services import registrar_acceso
from logs.serializers import RegistroAccesoSerializer

class CamposEstrictos:
    def to_internal_value(self, data):
        if hasattr(data, 'keys'):
            extras = set(data) - set(self.fields)
            if extras:
                raise serializers.ValidationError({k: 'Campo no admitido.' for k in extras})
        return super().to_internal_value(data)

class LectorAutenticado(BasePermission):
    def has_permission(self, request, view):
        return request.auth is not None

class AccesoUIDView(APIView):
    authentication_classes = [AutenticacionLector]
    permission_classes = [LectorAutenticado]

    def post(self, request):
        # Serializer separado: nunca se acepta persona, medio o resultado del cliente.
        class Datos(CamposEstrictos, serializers.Serializer):
            uid = serializers.CharField(max_length=128)
            acceso = serializers.IntegerField(min_value=1)
        datos = Datos(data=request.data)
        datos.is_valid(raise_exception=True)
        if datos.validated_data['acceso'] != request.auth.acceso_id:
            raise PermissionDenied('El lector no pertenece a este acceso.')
        tarjeta = CredencialRFID.objects.select_related('persona').filter(uid=datos.validated_data['uid']).first()
        registro = registrar_acceso(
            persona=tarjeta.persona if tarjeta else None, punto=request.auth.acceso,
            medio='uid', credencial_activa=tarjeta.estado if tarjeta else False,
        )
        return Response(RegistroAccesoSerializer(registro).data, status=201)
