from datetime import timedelta
import os

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from access_control.models import AutorizacionAcceso, PuntosAcceso
from access_control.models import CredencialRFID
from access_control.services import registrar_acceso
from logs.models import RegistroAcceso
from properties.models import PersonaVivienda, Terreno, TrabajadorTerreno, Vivienda
from users.models import Credencial, Persona


class Command(BaseCommand):
    help = 'Crea datos demo sin borrar ni reiniciar registros existentes.'

    def add_arguments(self, parser):
        parser.add_argument('--password', default=os.getenv('SMARTC_DEMO_PASSWORD', 'DemoSmartC-2026!'),
                            help='Contraseña local para las cinco cuentas demo nuevas.')

    @transaction.atomic
    def handle(self, *args, **options):
        try:
            validate_password(options['password'])
        except ValidationError as error:
            raise CommandError('; '.join(error.messages)) from error
        cuentas = {}
        nombres = ['admin', 'admin_otro', 'residente', 'trabajador', 'sin_permiso']
        for numero in range(1, 101):
            nombre = nombres[numero - 1] if numero <= len(nombres) else f'persona_{numero:03d}'
            username = {'residente': 'hec.residente', 'trabajador': 'e.hidalgo'}.get(nombre, f'demo_{nombre}')
            rut = self.rut_demo(90000000 + numero)
            # El RUT identifica la misma persona aunque cambie su nombre de login.
            ocupante = Persona.objects.filter(username=username).first()
            if ocupante and ocupante.rut != rut:
                raise CommandError(f'La cuenta {username} pertenece a otra persona; no se modificó.')
            usuario, nuevo = Persona.objects.get_or_create(
                rut=rut,
                defaults={'username': username, 'email': f'{nombre}@demo.example.com', 'first_name': nombre.title()},
            )
            if nuevo:
                if numero <= len(nombres):
                    usuario.set_password(options['password'])
                else:
                    usuario.set_unusable_password()
                usuario.save()
            elif usuario.email != f'{nombre}@demo.example.com':
                raise CommandError(f'El RUT demo de {username} ya existe con otros datos; no se modificó.')
            elif usuario.username != username:
                usuario.username = username
                usuario.save(update_fields=['username', 'updated_at'])
            cuentas[nombre] = usuario
        for nombre in ['admin', 'admin_otro']:
            Credencial.objects.get_or_create(
                persona=cuentas[nombre], defaults={'tipo': Credencial.TIPO_ADMINISTRADOR},
            )
        ahora = timezone.now()
        terrenos, puntos, viviendas = [], [], []
        for numero in range(1, 101):
            terreno, _ = Terreno.objects.get_or_create(
                nombre=f'Terreno demo {numero:03d}',
                defaults={'administrador': cuentas['admin' if numero % 2 else 'admin_otro'],
                          'ubicacion': f'Calle ficticia {numero}, Santiago'},
            )
            terrenos.append(terreno)
            vivienda, _ = Vivienda.objects.get_or_create(
                terreno=terreno, numero=f'DEMO-{numero:03d}',
                defaults={'nombre': f'Vivienda demo {numero:03d}', 'tipo': 'Casa'},
            )
            viviendas.append(vivienda)
            punto, _ = PuntosAcceso.objects.get_or_create(
                nombre=f'Acceso demo {numero:03d}',
                defaults={'terreno': terrenos[0] if numero == 2 else terreno, 'tipo': 'PEATONAL'},
            )
            puntos.append(punto)
            if numero >= 6:
                residente = cuentas[f'persona_{numero:03d}']
                PersonaVivienda.objects.get_or_create(
                    persona=residente, vivienda=vivienda, estado=True,
                    defaults={'rol': PersonaVivienda.Rol.PROPIETARIO},
                )
                self.autorizar(residente, punto, ahora)
        PersonaVivienda.objects.get_or_create(
            persona=cuentas['residente'], vivienda=viviendas[0], estado=True,
            defaults={'rol': PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR},
        )
        TrabajadorTerreno.objects.get_or_create(
            persona=cuentas['trabajador'], terreno=terrenos[0],
            defaults={'cargo': 'Mantención', 'fecha_inicio': ahora - timedelta(days=1),
                      'fecha_fin': ahora + timedelta(days=365)},
        )
        self.autorizar(cuentas['residente'], puntos[0], ahora)
        self.autorizar(cuentas['trabajador'], puntos[0], ahora)
        CredencialRFID.objects.get_or_create(uid='DEMO-UID-TRABAJADOR', defaults={'persona': cuentas['trabajador']})
        CredencialRFID.objects.get_or_create(uid='DEMO-UID-BLOQUEADA', defaults={'persona': cuentas['residente'], 'estado': False})
        # Dos puntos del mismo terreno: el vínculo de vivienda no autoriza al segundo.
        for nombre, punto, cantidad in [('residente', puntos[0], 12), ('residente', puntos[1], 12),
                                        ('trabajador', puntos[0], 1), ('sin_permiso', puntos[0], 1),
                                        ('persona_006', puntos[5], 1)]:
            persona = cuentas[nombre]
            existentes = RegistroAcceso.objects.filter(persona=persona, punto_acceso=punto).count()
            for _ in range(max(0, cantidad - existentes)):
                registrar_acceso(persona=persona, punto=punto)
        self.stdout.write(self.style.SUCCESS(
            'Carga lista: 100 personas, 100 terrenos, 100 viviendas y 100 accesos demo. '
            'Cuentas: demo_admin, demo_admin_otro, hec.residente, e.hidalgo, demo_sin_permiso. '
            'Las cuentas existentes conservan su contraseña y estado.',
        ))
        self.stdout.write(
            f'Variables Apidog: acceso_permitido={puntos[0].pk}, acceso_denegado={puntos[1].pk}, '
            f'acceso_otro_terreno={puntos[5].pk}, persona_residente={cuentas["residente"].pk}, '
            f'terreno_propio={terrenos[0].pk}, terreno_ajeno={terrenos[5].pk}',
        )

    @staticmethod
    def autorizar(persona, punto, ahora):
        AutorizacionAcceso.objects.get_or_create(
            persona=persona, punto_acceso=punto,
            defaults={'fecha_inicio': ahora - timedelta(days=1), 'fecha_fin': ahora + timedelta(days=365)},
        )

    @staticmethod
    def rut_demo(numero):
        suma = sum(int(digito) * (2 + i % 6) for i, digito in enumerate(reversed(str(numero))))
        verificador = 11 - suma % 11
        return f'{numero}-' + ({11: '0', 10: 'K'}.get(verificador, str(verificador)))
