from django.db.models import Q

from core.permissions import es_administrador
from core.viewsets import MaestroViewSet

from .models import AutorizacionAcceso, PuntosAcceso, CredencialRFID
from .serializers import AutorizacionAccesoSerializer, PuntoAccesoSerializer
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied


class CredencialRFIDSerializer(serializers.ModelSerializer):
    class Meta:
        model = CredencialRFID
        fields = ['id', 'persona', 'uid', 'estado']
        extra_kwargs = {'uid': {'min_length': 3}}


class CredencialRFIDViewSet(MaestroViewSet):
    queryset = CredencialRFID.objects.select_related('persona')
    serializer_class = CredencialRFIDSerializer
    ordering_fields = ['id', 'uid', 'estado']

    def personas_administradas(self):
        from users.views import PersonaViewSet
        vista = PersonaViewSet()
        vista.request = self.request
        return vista.get_queryset()

    def get_queryset(self):
        return self.queryset.filter(persona__in=self.personas_administradas())

    def validar_gestion(self, datos, instance=None):
        usuario = self.request.user
        if usuario.is_superuser:
            return
        if not usuario.terrenos_administrados.exists():
            raise PermissionDenied('Solo el administrador de terreno gestiona tarjetas.')
        for persona in (getattr(instance, 'persona', None), datos.get('persona')):
            if persona and not self.personas_administradas().filter(pk=persona.pk).exists():
                raise PermissionDenied('El titular no pertenece a tu ámbito.')


class PuntoAccesoViewSet(MaestroViewSet):
    """Permite listar, consultar, crear, actualizar y eliminar puntos de acceso."""

    queryset = PuntosAcceso.objects.all()
    serializer_class = PuntoAccesoSerializer

    def get_queryset(self):
        puntos = super().get_queryset()
        usuario = self.request.user
        if es_administrador(usuario) or usuario.terrenos_administrados.exists():
            return puntos
        if not usuario.is_authenticated:
            return puntos.none()
        return puntos.filter(
            Q(terreno__administrador=usuario)
            | Q(autorizaciones_acceso__persona=usuario, autorizaciones_acceso__estado=True)
            | Q(terreno__trabajadores__persona=usuario, terreno__trabajadores__estado=True)
            | Q(terreno__viviendas__personas_vinculadas__persona=usuario,
                terreno__viviendas__personas_vinculadas__estado=True)
        ).distinct()


class AutorizacionAccesoViewSet(MaestroViewSet):
    queryset = AutorizacionAcceso.objects.select_related('persona', 'punto_acceso').all()
    serializer_class = AutorizacionAccesoSerializer

    def get_queryset(self):
        autorizaciones = super().get_queryset()
        if es_administrador(self.request.user) or self.request.user.terrenos_administrados.exists():
            return autorizaciones
        return autorizaciones.filter(persona=self.request.user)
