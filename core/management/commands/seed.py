"""Datos ficticios aislados de los demos históricos y de las cuentas reales."""
from collections import defaultdict
from datetime import timedelta
import os

from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import MultipleObjectsReturned, ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from access_control.models import (
    AutorizacionAcceso, CredencialRFID, DispositivoLector, Invitacion, PuntosAcceso,
)
from access_control.services import canjear_invitacion, registrar_acceso
from logs.models import RegistroAcceso
from properties.models import PersonaVivienda, Terreno, TrabajadorTerreno, Vivienda
from users.models import Credencial, Persona


ROLES = (
    'admin', 'admin_otro', 'propietario_admin', 'propietario', 'arrendatario',
    'conviviente', 'trabajador', 'operador', 'sin_permiso',
)
NOMBRES = ('Valentina', 'Matías', 'Camila', 'Diego', 'Antonia', 'Tomás',
           'Javiera', 'Nicolás', 'Catalina', 'Sebastián')
APELLIDOS = ('Soto', 'Rojas', 'Muñoz', 'Silva', 'Torres', 'Vargas',
             'Castro', 'Morales', 'Fuentes', 'Herrera')
SECTOR = ('Los Aromos', 'Las Acacias', 'Los Olivos', 'El Maitén', 'Vista Cordillera')
CODIGOS_SEGUROS = {
    'blank', 'null', 'invalid', 'unique', 'unique_together', 'max_length', 'min_length',
    'max_value', 'min_value', 'invalid_choice', 'password_too_short',
    'password_too_similar', 'password_too_common', 'password_entirely_numeric',
    'constraint_violated',
}


def rut_ficticio(numero):
    suma = sum(int(digito) * (2 + i % 6) for i, digito in enumerate(reversed(str(numero))))
    dv = 11 - suma % 11
    return f'{numero}-' + {11: '0', 10: 'K'}.get(dv, str(dv))


class Command(BaseCommand):
    help = ('Crea 100 registros ficticios por maestro y escenarios Apidog. '
            'Requiere SMARTC_SEED_ENABLED, SMARTC_SEED_PASSWORD y SMARTC_SEED_READER_KEY.')

    @transaction.atomic
    def handle(self, *args, **options):
        if os.getenv('SMARTC_SEED_ENABLED', '').lower() not in ('1', 'true'):
            raise CommandError('Habilita SMARTC_SEED_ENABLED=1 solo en una base de demostración o pruebas.')
        self.password = os.getenv('SMARTC_SEED_PASSWORD', '')
        self.reader_key = os.getenv('SMARTC_SEED_READER_KEY', '')
        if not self.password or len(self.reader_key) < 24:
            raise CommandError('Configura SMARTC_SEED_PASSWORD y SMARTC_SEED_READER_KEY (mínimo 24 caracteres).')
        self.resumen = defaultdict(lambda: {'creados': 0, 'existentes': 0})
        self.ahora = timezone.now()
        self.contexto = 'inicio'
        self.modelo_validado = Persona
        try:
            self.personas = self.crear_personas()
            self.maestros()
            self.relaciones()
            self.credenciales()
            self.invitaciones()
            self.historial()
        except ValidationError as error:
            raise CommandError(
                f'Validación fallida en {self.contexto}: {self.diagnostico_seguro(error)}. '
                'Se revirtió toda la carga.'
            ) from None
        except MultipleObjectsReturned:
            raise CommandError(
                f'Registros ambiguos en {self.contexto}: hay varias coincidencias para una clave de semillas. '
                'Se revirtió toda la carga.'
            ) from None
        self.imprimir_resumen()

    def diagnostico_seguro(self, error):
        """Solo nombres de campos conocidos y códigos permitidos, nunca valores/messages/params."""
        campos = {f.name for f in self.modelo_validado._meta.fields} | {'__all__', 'password'}
        errores = error.error_dict if hasattr(error, 'error_dict') else {'password': error.error_list}
        detalles = []
        for campo, lista in errores.items():
            nombre = campo if campo in campos else '__all__'
            codigos = sorted({e.code if e.code in CODIGOS_SEGUROS else 'invalid' for e in lista})
            detalles.append(f'{nombre} [{", ".join(codigos)}]')
        return '; '.join(detalles)

    def contar(self, modelo, creado):
        self.resumen[modelo._meta.label]['creados' if creado else 'existentes'] += 1

    def obtener(self, modelo, *, clave, datos=None, referencias=None):
        self.contexto = modelo._meta.label
        self.modelo_validado = modelo
        objeto, creado = modelo.objects.get_or_create(**clave, defaults=datos or {})
        for campo, esperado in (referencias or {}).items():
            if getattr(objeto, campo) != esperado:
                raise CommandError(f'Colisión en {modelo._meta.label}: el registro no pertenece al escenario esperado. Se revirtió la carga.')
        if creado:
            objeto.full_clean(exclude=[f.name for f in modelo._meta.fields if f.generated])
        self.contar(modelo, creado)
        return objeto, creado

    def crear_personas(self):
        personas = {}
        for i in range(1, 101):
            self.contexto = 'users.Persona'
            self.modelo_validado = Persona
            rol = ROLES[i - 1] if i <= len(ROLES) else f'persona_{i:03d}'
            username = f'seed_{rol}'
            rut = rut_ficticio(91000000 + i)
            email = f'scseed-{i:03d}@example.invalid'
            # Tres identificadores reservados: no adoptar una cuenta por su nombre solamente.
            conflicto = Persona.objects.filter(username=username).exclude(rut=rut).exists()
            conflicto |= Persona.objects.filter(email=email).exclude(rut=rut).exists()
            existente = Persona.objects.filter(rut=rut).first()
            if conflicto or (existente and (existente.username != username or existente.email != email)):
                raise CommandError('Colisión de identidad de semillas; no se modificó ninguna cuenta.')
            datos = {'username': username, 'email': email,
                     'first_name': NOMBRES[(i - 1) % 10],
                     'last_name': APELLIDOS[((i - 1) // 10) % 10]}
            if i > 2:
                responsable = 'admin' if i <= len(ROLES) or i % 2 else 'admin_otro'
                datos['creada_por'] = personas[responsable]
            if i <= len(ROLES):
                # Validar antes de persistir; el valor procede exclusivamente del entorno.
                self.contexto = 'SMARTC_SEED_PASSWORD (validadores de contraseña)'
                validate_password(self.password, user=Persona(rut=rut, **datos))
                self.contexto = 'users.Persona'
            persona, nueva = Persona.objects.get_or_create(rut=rut, defaults=datos)
            if nueva:
                if i <= len(ROLES):
                    persona.set_password(self.password)
                else:
                    persona.set_unusable_password()
                persona.full_clean()
                persona.save(update_fields=['password', 'updated_at'])
            self.contar(Persona, nueva)
            personas[rol] = persona
        return personas

    def maestros(self):
        self.terrenos, self.viviendas, self.puntos = [], [], []
        for i in range(1, 101):
            admin = self.personas['admin' if i % 2 else 'admin_otro']
            terreno, _ = self.obtener(Terreno,
                clave={'nombre': f'SC-SEED-{i:03d} Condominio {SECTOR[(i - 1) % 5]}'},
                datos={'ubicacion': f'Calle Ficticia Los Arrayanes {100 + i}, La Serena', 'administrador': admin},
                referencias={'administrador_id': admin.pk})
            self.terrenos.append(terreno)
            terreno_vivienda = self.terrenos[0] if i == 2 else terreno
            vivienda, _ = self.obtener(Vivienda,
                clave={'nombre': f'SC-SEED-{i:03d} Casa Los Arrayanes'},
                datos={'terreno': terreno_vivienda, 'numero': f'SC-SEED-{i:03d}', 'tipo': 'Casa' if i % 3 else 'Departamento'},
                referencias={'terreno_id': terreno_vivienda.pk, 'numero': f'SC-SEED-{i:03d}'})
            self.viviendas.append(vivienda)
            terreno_punto = self.terrenos[0] if i == 2 else terreno
            nombre = 'Portón vehicular' if i % 2 else 'Puerta peatonal'
            punto, _ = self.obtener(PuntosAcceso,
                clave={'nombre': f'SC-SEED-{i:03d} {nombre}'},
                datos={'terreno': terreno_punto, 'tipo': 'VEHICULAR' if i % 2 else 'PEATONAL'},
                referencias={'terreno_id': terreno_punto.pk})
            self.puntos.append(punto)

    def autorizar(self, persona, punto):
        return self.obtener(AutorizacionAcceso,
            clave={'persona': persona, 'punto_acceso': punto},
            datos={'fecha_inicio': self.ahora - timedelta(days=1), 'fecha_fin': self.ahora + timedelta(days=365)})[0]

    def relaciones(self):
        for i, rol in enumerate(('propietario_admin', 'propietario', 'arrendatario', 'conviviente')):
            vivienda = self.viviendas[1] if rol == 'propietario' else self.viviendas[0]
            self.obtener(PersonaVivienda,
                clave={'persona': self.personas[rol], 'vivienda': vivienda},
                datos={'rol': ('PROPIETARIO_ADMINISTRADOR', 'PROPIETARIO', 'ARRENDATARIO', 'CONVIVIENTE')[i]})
            self.autorizar(self.personas[rol], self.puntos[i % 2])
        for rol, cargo in [('trabajador', 'Técnico de mantención'), ('operador', 'Operador de acceso')]:
            self.obtener(TrabajadorTerreno,
                clave={'persona': self.personas[rol], 'terreno': self.terrenos[0]},
                datos={'cargo': cargo, 'fecha_inicio': self.ahora - timedelta(days=1), 'fecha_fin': self.ahora + timedelta(days=365)})
            self.autorizar(self.personas[rol], self.puntos[0])
        for i in range(10, 101):
            persona = self.personas[f'persona_{i:03d}']
            self.obtener(PersonaVivienda, clave={'persona': persona, 'vivienda': self.viviendas[i - 1]},
                         datos={'rol': PersonaVivienda.Rol.PROPIETARIO})
            self.autorizar(persona, self.puntos[i - 1])

    def credenciales(self):
        for rol, tipo in [('admin', 'ADMINISTRADOR'), ('admin_otro', 'ADMINISTRADOR'), ('operador', 'OPERADOR')]:
            self.obtener(Credencial, clave={'persona': self.personas[rol]}, datos={'tipo': tipo}, referencias={'tipo': tipo})
        self.tarjeta_activa, _ = self.obtener(CredencialRFID, clave={'uid': 'SC-SEED-RFID-ACTIVA'},
            datos={'persona': self.personas['trabajador']}, referencias={'persona_id': self.personas['trabajador'].pk})
        self.tarjeta_bloqueada, _ = self.obtener(CredencialRFID, clave={'uid': 'SC-SEED-RFID-BLOQUEADA'},
            datos={'persona': self.personas['propietario_admin'], 'estado': False},
            referencias={'persona_id': self.personas['propietario_admin'].pk})
        self.lector, _ = self.obtener(DispositivoLector, clave={'nombre': 'SC-SEED Lector portón vehicular'},
            datos={'acceso': self.puntos[0], 'clave_hash': make_password(self.reader_key)},
            referencias={'acceso_id': self.puntos[0].pk})

    def invitaciones(self):
        self.qrs = {}
        nombres = [('vigente', 'Camila Soto'), ('vencida', 'Diego Rojas'),
                   ('revocada', 'Antonia Silva'), ('utilizada', 'Tomás Torres'),
                   ('ajustable', 'Javiera Castro'), ('puerta_incorrecta', 'Nicolás Vargas')]
        for estado, nombre in nombres:
            emision = self.ahora - timedelta(minutes=60 if estado == 'vencida' else 5)
            invitacion, nueva = self.obtener(Invitacion,
                clave={'solicitante': self.personas['propietario_admin'], 'acceso': self.puntos[0],
                       'nombre_invitado': f'{nombre} [SC-SEED-{estado}]'},
                datos={'duracion_minutos': 30, 'vence_en': emision + timedelta(minutes=30)})
            if nueva:
                # Fixtures históricas coherentes: auto_now_add no acepta emitir en el pasado.
                invitacion.emitida_en = emision
                if estado == 'revocada':
                    invitacion.revocada_en = emision + timedelta(minutes=1)
                invitacion.save(update_fields=['emitida_en', 'revocada_en'])
            self.qrs[estado] = invitacion

    def intento(self, numero, *, persona=None, punto=None, medio='movil', tarjeta=None, qr=None):
        punto = punto or self.puntos[0]
        marca = f'[SC-SEED-INTENTO-{numero:03d}]'
        existentes = RegistroAcceso.objects.filter(motivo__endswith=marca)
        if existentes.count() > 1:
            raise CommandError('Intentos de semillas ambiguos; se revirtió la carga.')
        registro = existentes.first()
        if registro:
            if (registro.persona_id != (persona.pk if persona else None)
                    or registro.punto_acceso_id != punto.pk or registro.medio != medio
                    or registro.invitacion_id != (qr.pk if qr else None)):
                raise CommandError('Colisión de intento de semillas; se revirtió la carga.')
            self.contar(RegistroAcceso, False)
            return
        if qr:
            respuesta = canjear_invitacion(codigo=qr.codigo_qr, punto=punto)
            registro = RegistroAcceso.objects.get(pk=respuesta['intento_id'])
        else:
            registro = registrar_acceso(persona=persona, punto=punto, medio=medio,
                                         credencial_activa=tarjeta.estado if tarjeta else True)
        registro.motivo = f'{registro.motivo} {marca}'
        registro.save(update_fields=['motivo'])
        self.contar(RegistroAcceso, True)

    def historial(self):
        for i in range(1, 31):
            self.intento(i, persona=self.personas['propietario_admin'], punto=self.puntos[0 if i % 2 else 1])
        self.intento(31, persona=self.personas['trabajador'], medio='uid', tarjeta=self.tarjeta_activa)
        self.intento(32, persona=self.personas['propietario_admin'], medio='uid', tarjeta=self.tarjeta_bloqueada)
        self.intento(33, persona=self.personas['sin_permiso'])
        self.intento(34, persona=self.personas['persona_010'], punto=self.puntos[9])
        self.intento(35, medio='qr', qr=self.qrs['utilizada'])
        self.intento(36, medio='qr', qr=self.qrs['utilizada'])
        self.intento(37, medio='qr', qr=self.qrs['vencida'])
        self.intento(38, medio='qr', qr=self.qrs['revocada'])

    def imprimir_resumen(self):
        self.stdout.write('Semillas SC-SEED (sin modificar registros existentes):')
        for modelo, valores in sorted(self.resumen.items()):
            self.stdout.write(f"{modelo}: creados={valores['creados']}, existentes={valores['existentes']}")
        self.stdout.write('Cuentas de prueba (contraseñas conservadas si ya existían):')
        for rol in ROLES:
            persona = self.personas[rol]
            self.stdout.write(f'{persona.username}: persona_id={persona.pk}, rol={rol}, activa={persona.is_active}')
        self.stdout.write(f'terreno_propio={self.terrenos[0].pk}, terreno_ajeno={self.terrenos[1].pk}, '
                          f'vivienda_propia={self.viviendas[0].pk}, vivienda_vecina={self.viviendas[1].pk}, '
                          f'acceso_permitido={self.puntos[0].pk}, acceso_denegado={self.puntos[1].pk}, '
                          f'acceso_otro_terreno={self.puntos[9].pk}, lector_id={self.lector.pk}')
        self.stdout.write(f'rfid_activa_id={self.tarjeta_activa.pk}, rfid_bloqueada_id={self.tarjeta_bloqueada.pk}')
        for escenario, invitacion in self.qrs.items():
            self.stdout.write(f'qr_{escenario}_id={invitacion.pk}')
        self.stdout.write('Los códigos QR se consultan por API con JWT autorizado; no se imprimen. '
                          'Las vigencias, consumos, revocaciones y credenciales existentes no se restablecen.')
