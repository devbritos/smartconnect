from django.db import transaction
from django.utils import timezone
import secrets

from logs.models import RegistroAcceso
from .models import AutorizacionAcceso


@transaction.atomic
def registrar_acceso(*, persona, punto, medio='movil', credencial_activa=True):
    ahora = timezone.now()
    permitido = False
    if persona is None:
        motivo = 'UID desconocido.'
    elif not credencial_activa:
        motivo = 'Credencial bloqueada.'
    elif not persona.is_active:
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
        resultado='PERMITIDO' if permitido else 'DENEGADO', motivo=motivo, medio=medio,
    )


@transaction.atomic
def canjear_invitacion(*, codigo, punto):
    from .models import Invitacion
    ahora = timezone.now()
    invitacion = Invitacion.objects.select_for_update().filter(codigo_qr=codigo).first()
    # MariaDB puede usar collation insensible a mayúsculas. El código-credencial
    # exige coincidencia exacta, independientemente de la collation de la BD.
    if invitacion and not secrets.compare_digest(invitacion.codigo_qr.encode(), codigo.encode()):
        invitacion = None
    permitido = False
    if invitacion is None:
        motivo = 'Código desconocido.'
    elif invitacion.acceso_id != punto.pk:
        motivo = 'Invitación no válida para este acceso.'
    elif invitacion.utilizada_en:
        motivo = 'Invitación ya utilizada.'
    elif invitacion.revocada_en:
        motivo = 'Invitación revocada.'
    elif invitacion.vence_en <= ahora:
        motivo = 'Invitación vencida.'
    elif not punto.estado or not punto.terreno.estado:
        motivo = 'Punto de acceso o terreno inactivo.'
    else:
        # La actualización condicional refuerza el uso único; consumo e intento
        # pertenecen a la misma transacción. La excepción revierte ambos.
        permitido = bool(Invitacion.objects.filter(
            pk=invitacion.pk, utilizada_en__isnull=True,
            revocada_en__isnull=True, vence_en__gt=ahora,
        ).update(utilizada_en=ahora))
        motivo = 'Invitación vigente.' if permitido else 'Invitación ya utilizada o no vigente.'
    registro = RegistroAcceso.objects.create(
        punto_acceso=punto, medio='qr', invitacion=invitacion,
        solicitante=invitacion.solicitante if invitacion else None,
        nombre_invitado=invitacion.nombre_invitado if invitacion else '',
        resultado='PERMITIDO' if permitido else 'DENEGADO', motivo=motivo,
    )
    respuesta = {'intento_id': registro.pk, 'resultado': registro.resultado.lower(), 'motivo': motivo}
    if permitido:
        respuesta.update({
            'persona': {'nombre': invitacion.nombre_invitado, 'tipo': 'invitado'},
            'acceso': {'id': punto.pk, 'nombre': punto.nombre},
            'invitacion_estado': 'utilizada',
        })
    return respuesta
