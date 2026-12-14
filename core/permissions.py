from rest_framework.permissions import BasePermission, SAFE_METHODS

from users.models import Credencial


def es_administrador(usuario):
    """Reconoce al administrador global sin depender de un vínculo de vivienda."""
    return bool(
        usuario and usuario.is_authenticated and usuario.is_active
        and (usuario.is_superuser or Credencial.objects.filter(
            persona=usuario, tipo=Credencial.TIPO_ADMINISTRADOR, estado=True,
        ).exists())
    )


class ConsultaAutenticadaGestionAdministrativa(BasePermission):
    message = 'Necesitas una credencial activa de administrador para gestionar estos datos.'

    def has_permission(self, request, view):
        usuario = request.user
        if not usuario or not usuario.is_authenticated or not usuario.is_active:
            return False
        return request.method in SAFE_METHODS or es_administrador(usuario)
