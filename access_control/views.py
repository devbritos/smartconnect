from django.db.models import Q

from core.permissions import es_administrador
from core.viewsets import MaestroViewSet

from .models import AutorizacionAcceso, PuntosAcceso
from .serializers import AutorizacionAccesoSerializer, PuntoAccesoSerializer
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied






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
