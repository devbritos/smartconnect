from django.db import transaction
from django.utils import timezone

from logs.models import RegistroAcceso
from .models import AutorizacionAcceso


@transaction.atomic
def registrar_acceso(*, persona, punto):
    ahora = timezone.now()
    permitido = False
    if not persona.is_active:
        motivo = 'Persona inactiva.'
    elif not punto.estado or not punto.terreno.estado:
        motivo = 'Punto de acceso o terreno inactivo.'
    elif AutorizacionAcceso.objects.filter(
        persona=persona, punto_acceso=punto, estado=True,
        fecha_inicio__lte=ahora, fecha_fin__gte=ahora,
    ).exists():
        permitido, motivo = True, 'Autorización vigente.'
    else:
        motivo = 'Sin autorización activa y vigente para este punto.'
    return RegistroAcceso.objects.create(
        persona=persona, punto_acceso=punto, operador=persona,
        resultado='PERMITIDO' if permitido else 'DENEGADO', motivo=motivo,
    )
