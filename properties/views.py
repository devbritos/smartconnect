from .serializers import TerrenoSerializer, ViviendaSerializer , AsignarPersonaSerializer
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db import IntegrityError, transaction
from django.db.models import Q

from core.permissions import es_administrador
from core.viewsets import MaestroViewSet

from .models import Terreno, Vivienda, PersonaVivienda
from .permissions import EsAdministradorDeViviendas
from rest_framework.exceptions import PermissionDenied

# Create your views here.


class ViviendaViewSet(MaestroViewSet):
    """Permite listar, consultar, crear, actualizar y eliminar viviendas."""

    queryset = Vivienda.objects.all()
    serializer_class = ViviendaSerializer
    permission_classes = [EsAdministradorDeViviendas]

    def get_queryset(self):
        viviendas = super().get_queryset()
        usuario = self.request.user
        if es_administrador(usuario) or usuario.terrenos_administrados.exists():
            return viviendas
        if not usuario.is_authenticated:
            return viviendas.none()
        return viviendas.filter(
            Q(terreno__administrador=usuario)
            | Q(personas_vinculadas__persona=usuario, personas_vinculadas__estado=True)
        ).distinct()

    @action(
        detail=True, methods=['post'], url_path='asignar-persona',
        serializer_class=AsignarPersonaSerializer,
    )
    @transaction.atomic
    def asignar_persona(self, request, pk=None):

        vivienda = self.get_object()
        if not request.user.is_superuser and vivienda.terreno.administrador_id != request.user.pk and not PersonaVivienda.objects.filter(
            persona=request.user, vivienda=vivienda, estado=True,
            rol=PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR,
        ).exists():
            raise PermissionDenied('No administras esta vivienda.')

        if not vivienda.estado or not vivienda.terreno.estado:
            return Response(
                {'detail': 'La vivienda y su terreno deben estar activos para asignar personas.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        persona = serializer.validated_data['persona']

        existe_vinculo = PersonaVivienda.objects.filter(
            persona=persona,
            vivienda=vivienda,
            estado=True
        ).exists()

        if existe_vinculo:
            return Response(
                {"detail": "La persona ya está vinculada a esta vivienda."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # El bloque interno permite consultar tras una colisión de unicidad.
            with transaction.atomic():
                vinculo = serializer.save(vivienda=vivienda, estado=True)
        except IntegrityError:
            if not PersonaVivienda.objects.filter(
                persona=persona, vivienda=vivienda, estado=True,
            ).exists():
                raise
            return Response(
                {"detail": "La persona ya está vinculada a esta vivienda."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "Persona asignada correctamente",
                "id": vinculo.id
            },
            status=status.HTTP_201_CREATED
        )


class TerrenoViewSet(MaestroViewSet):
    """Administración global y consulta de los terrenos relacionados con la persona."""
    queryset = Terreno.objects.all()
    serializer_class = TerrenoSerializer
    def get_queryset(self):
        terrenos = super().get_queryset()
        usuario = self.request.user
        if es_administrador(usuario) or usuario.terrenos_administrados.exists():
            return terrenos
        if not usuario.is_authenticated:
            return terrenos.none()
        return terrenos.filter(
            Q(administrador=usuario)
            | Q(viviendas__personas_vinculadas__persona=usuario,
                viviendas__personas_vinculadas__estado=True)
            | Q(trabajadores__persona=usuario, trabajadores__estado=True)
            | Q(puntos_acceso__autorizaciones_acceso__persona=usuario, puntos_acceso__autorizaciones_acceso__estado=True)
        ).distinct()

    @action(detail=True, methods=['patch'], url_path='duracion-invitaciones')
    @transaction.atomic
    def duracion_invitaciones(self, request, pk=None):
        from access_control.invitations import DuracionSerializer
        from access_control.models import CambioDuracion
        terreno = Terreno.objects.select_for_update().get(pk=self.get_object().pk)
        if terreno.administrador_id != request.user.pk:
            raise PermissionDenied('Solo el administrador del terreno modifica la duración.')
        datos = DuracionSerializer(data=request.data)
        datos.is_valid(raise_exception=True)
        minutos = datos.validated_data['duracion_minutos']
        CambioDuracion.objects.create(terreno=terreno, actor=request.user,
                                     anterior=terreno.duracion_invitacion_minutos, nueva=minutos)
        terreno.duracion_invitacion_minutos = minutos
        terreno.save(update_fields=['duracion_invitacion_minutos'])
        return Response({'id': terreno.pk, 'duracion_minutos': minutos})




