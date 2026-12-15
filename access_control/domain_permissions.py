from django.utils import timezone
from properties.models import PersonaVivienda
from .models import AutorizacionAcceso


def administra_terreno(usuario, terreno):
    return bool(usuario.is_authenticated and usuario.is_active and terreno.administrador_id == usuario.pk)


def puede_invitar(usuario, acceso):
    if not acceso.estado or not acceso.terreno.estado:
        return False
    if administra_terreno(usuario, acceso.terreno):
        return True
    ahora = timezone.now()
    propietario = PersonaVivienda.objects.filter(
        persona=usuario, estado=True, vivienda__estado=True,
        vivienda__terreno=acceso.terreno,
        rol=PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR,
    ).exists()
    return propietario and AutorizacionAcceso.objects.filter(
        persona=usuario, punto_acceso=acceso, estado=True,
        fecha_inicio__lte=ahora, fecha_fin__gte=ahora,
    ).exists()
