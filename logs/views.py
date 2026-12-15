from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework import mixins, status
from rest_framework.exceptions import PermissionDenied
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ReadOnlyModelViewSet

from access_control.models import PuntosAcceso
from access_control.services import registrar_acceso
from .models import RegistroAcceso
from .serializers import CrearIntentoSerializer, FiltrosHistorialSerializer, RegistroAccesoSerializer


class HistorialPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class HistorialViewSet(ReadOnlyModelViewSet):
    ordering_fields = ['id', 'fecha', 'resultado', 'medio', 'persona', 'punto_acceso']
    ordering = ['-fecha', '-id']
    serializer_class = RegistroAccesoSerializer
    pagination_class = HistorialPagination
    permission_classes = [IsAuthenticated]

    def registros_autorizados(self):
        usuario = self.request.user
        return RegistroAcceso.objects.select_related('persona', 'punto_acceso').filter(
            Q(persona=usuario) | Q(punto_acceso__terreno__administrador=usuario) | Q(solicitante=usuario),
        )

    def get_queryset(self):
        # El alcance se resuelve antes de procesar los filtros del cliente.
        registros = self.registros_autorizados()
        filtros = FiltrosHistorialSerializer(data=self.request.query_params)
        filtros.is_valid(raise_exception=True)
        campos = {
            'persona': 'persona_id', 'acceso': 'punto_acceso_id',
            'terreno': 'punto_acceso__terreno_id', 'resultado': 'resultado',
            'desde': 'fecha__gte', 'hasta': 'fecha__lte',
        }
        return registros.filter(**{campos[k]: v for k, v in filtros.validated_data.items()})

    def get_object(self):
        registro = get_object_or_404(RegistroAcceso, pk=self.kwargs['pk'])
        if not self.registros_autorizados().filter(pk=registro.pk).exists():
            raise PermissionDenied('No tienes permiso para consultar este intento.')
        return registro


class IntentoAccesoViewSet(mixins.CreateModelMixin, HistorialViewSet):
    def get_serializer_class(self):
        return CrearIntentoSerializer if self.action == 'create' else RegistroAccesoSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        punto = get_object_or_404(
            PuntosAcceso.objects.select_related('terreno'), pk=serializer.validated_data['acceso'],
        )
        registro = registrar_acceso(persona=request.user, punto=punto)
        return Response(RegistroAccesoSerializer(registro).data, status=status.HTTP_201_CREATED)
