from django.db import transaction
from django.db.models.deletion import ProtectedError, RestrictedError
from rest_framework import viewsets
from rest_framework.exceptions import APIException
from rest_framework.exceptions import PermissionDenied
from django.db.models import Q

from .permissions import ConsultaAutenticadaGestionAdministrativa


class ConflictoDeRelaciones(APIException):
    status_code = 409
    default_detail = 'No se puede eliminar el registro porque tiene relaciones que lo protegen.'
    default_code = 'relaciones_protegidas'


class MaestroViewSet(viewsets.ModelViewSet):
    permission_classes = [ConsultaAutenticadaGestionAdministrativa]
    ordering_fields = ['id', 'nombre', 'username', 'first_name', 'fecha_inicio', 'fecha_fin']
    ordering = ['id']

    def get_queryset(self):
        queryset = super().get_queryset()
        usuario = self.request.user
        if not usuario.is_authenticated:
            return queryset.none()
        if usuario.is_superuser:
            return queryset
        modelo = queryset.model._meta.model_name
        if modelo == 'terreno':
            from .permissions import terrenos_visibles
            return queryset.filter(pk__in=terrenos_visibles(usuario))
        if modelo in ('vivienda', 'puntosacceso'):
            # Las vistas concretas reducen adicionalmente el alcance de residentes.
            from .permissions import terrenos_visibles
            return queryset.filter(terreno__in=terrenos_visibles(usuario))
        if modelo == 'autorizacionacceso':
            return queryset.filter(Q(persona=usuario) | Q(punto_acceso__terreno__administrador=usuario))
        if modelo == 'persona':
            return queryset.filter(
                Q(pk=usuario.pk)
                | Q(creada_por=usuario)
                | Q(vinculos_vivienda__vivienda__terreno__administrador=usuario, vinculos_vivienda__estado=True)
                | Q(vinculos_trabajo__terreno__administrador=usuario, vinculos_trabajo__estado=True)
                | Q(autorizaciones_acceso__punto_acceso__terreno__administrador=usuario)
                | Q(vinculos_vivienda__vivienda__in=usuario.vinculos_vivienda.filter(
                    estado=True, rol='PROPIETARIO_ADMINISTRADOR',
                ).values('vivienda'), vinculos_vivienda__estado=True)
            ).distinct()
        return queryset

    def validar_gestion(self, datos, instance=None):
        usuario = self.request.user
        if usuario.is_superuser:
            return
        modelo = self.queryset.model._meta.model_name
        if modelo == 'persona':
            if not usuario.terrenos_administrados.exists():
                raise PermissionDenied('Solo un administrador de terreno gestiona personas de su ámbito.')
            return
        if modelo == 'terreno':
            if instance and instance.administrador_id != usuario.pk:
                raise PermissionDenied('No administras este terreno.')
            if datos.get('administrador', usuario).pk != usuario.pk:
                raise PermissionDenied('No puedes transferir la administración del terreno.')
            return
        campo = 'punto_acceso' if modelo == 'autorizacionacceso' else 'terreno'
        anterior = getattr(instance, campo, None) if instance else None
        nuevo = datos.get(campo, anterior)
        for relacion in (anterior, nuevo):
            if relacion is None:
                continue
            terreno = relacion.terreno if campo == 'punto_acceso' else relacion
            if terreno.administrador_id != usuario.pk:
                raise PermissionDenied('No administras el terreno de esta operación.')

    def perform_create(self, serializer):
        self.validar_gestion(serializer.validated_data)
        if self.queryset.model._meta.model_name == 'persona':
            serializer.save(creada_por=self.request.user)
        else:
            serializer.save()

    def perform_update(self, serializer):
        self.validar_gestion(serializer.validated_data, serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self.validar_gestion({}, instance)
        try:
            with transaction.atomic():
                instance.delete()
        except (ProtectedError, RestrictedError) as error:
            raise ConflictoDeRelaciones() from error
