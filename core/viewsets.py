from django.db import transaction
from django.db.models.deletion import ProtectedError, RestrictedError
from rest_framework import viewsets
from rest_framework.exceptions import APIException

from .permissions import ConsultaAutenticadaGestionAdministrativa


class ConflictoDeRelaciones(APIException):
    status_code = 409
    default_detail = 'No se puede eliminar el registro porque tiene relaciones que lo protegen.'
    default_code = 'relaciones_protegidas'


class MaestroViewSet(viewsets.ModelViewSet):
    permission_classes = [ConsultaAutenticadaGestionAdministrativa]

    def perform_destroy(self, instance):
        try:
            with transaction.atomic():
                instance.delete()
        except (ProtectedError, RestrictedError) as error:
            raise ConflictoDeRelaciones() from error
