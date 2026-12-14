from rest_framework.permissions import BasePermission, SAFE_METHODS

from users.models import Credencial
from django.db.models import Q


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
        if request.method in SAFE_METHODS or usuario.is_superuser:
            return True
        if getattr(view, 'action', '') == 'asignar_persona':
            return (usuario.terrenos_administrados.exists() or usuario.vinculos_vivienda.filter(
                estado=True, rol='PROPIETARIO_ADMINISTRADOR', vivienda__estado=True,
            ).exists())
        return es_administrador(usuario) or usuario.terrenos_administrados.exists()


def terrenos_visibles(usuario):
    from properties.models import Terreno
    return Terreno.objects.filter(
        Q(administrador=usuario)
        | Q(viviendas__personas_vinculadas__persona=usuario, viviendas__personas_vinculadas__estado=True)
        | Q(trabajadores__persona=usuario, trabajadores__estado=True)
        | Q(puntos_acceso__autorizaciones_acceso__persona=usuario, puntos_acceso__autorizaciones_acceso__estado=True)
    ).distinct()
