from datetime import timedelta
from io import StringIO
import os
import secrets
from unittest.mock import patch

from django.apps import apps
from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import CommandError
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from access_control.models import AutorizacionAcceso, CredencialRFID, DispositivoLector, Invitacion, PuntosAcceso
from logs.models import RegistroAcceso
from properties.models import PersonaVivienda, Terreno, TrabajadorTerreno, Vivienda
from users.models import Credencial, Persona


def entorno_prueba():
    return {'SMARTC_SEED_ENABLED': '1', 'SMARTC_SEED_PASSWORD': secrets.token_urlsafe(36),
            'SMARTC_SEED_READER_KEY': secrets.token_urlsafe(36)}


def cargar(entorno):
    salida = StringIO()
    with patch.dict(os.environ, entorno):
        call_command('seed', stdout=salida)
    return salida.getvalue()


def foto():
    return {modelo._meta.label: list(modelo.objects.order_by('pk').values())
            for app in ('users', 'properties', 'access_control', 'logs')
            for modelo in apps.get_app_config(app).get_models()}


class SeedSeguridadTests(TestCase):
    def test_error_de_password_indica_codigo_sin_exponer_secreto(self):
        entorno = entorno_prueba()
        entorno['SMARTC_SEED_PASSWORD'] = '123'
        with self.assertRaises(CommandError) as capturado:
            cargar(entorno)
        mensaje = str(capturado.exception)
        self.assertIn('SMARTC_SEED_PASSWORD', mensaje)
        self.assertIn('password_too_short', mensaje)
        self.assertNotIn(entorno['SMARTC_SEED_PASSWORD'], mensaje)
        self.assertEqual(Persona.objects.count(), 0)

    def test_error_de_modelo_indica_campo_sin_imprimir_valores(self):
        secreto = secrets.token_urlsafe(36)
        error = ValidationError({'email': ValidationError(secreto, code='invalid', params={'value': secreto})})
        with patch('core.management.commands.seed.Persona.full_clean', side_effect=error):
            with self.assertRaises(CommandError) as capturado:
                cargar(entorno_prueba())
        mensaje = str(capturado.exception)
        self.assertIn('users.Persona', mensaje)
        self.assertIn('email [invalid]', mensaje)
        self.assertNotIn(secreto, mensaje)
        self.assertIsNone(capturado.exception.__cause__)
        self.assertEqual(Persona.objects.count(), 0)

    def test_error_ambiguo_indica_modelo_y_revierte_la_carga(self):
        admin = Persona.objects.create_user(username='ajeno', email='ajeno@example.invalid', rut='12345678-5')
        for _ in range(2):
            Terreno.objects.create(nombre='SC-SEED-001 Condominio Los Aromos', administrador=admin)
        antes = foto()
        with self.assertRaises(CommandError) as capturado:
            cargar(entorno_prueba())
        self.assertIn('Registros ambiguos en properties.Terreno', str(capturado.exception))
        self.assertTrue(antes == foto())

    def test_requiere_habilitacion_y_secretos_antes_de_escribir(self):
        for entorno in ({}, {'SMARTC_SEED_ENABLED': '1'},
                        {'SMARTC_SEED_ENABLED': '1', 'SMARTC_SEED_PASSWORD': '123',
                         'SMARTC_SEED_READER_KEY': secrets.token_urlsafe(36)}):
            with patch.dict(os.environ, entorno, clear=True), self.assertRaises(CommandError):
                call_command('seed', stdout=StringIO())
            self.assertEqual(Persona.objects.count(), 0)

    def test_colision_de_cuenta_no_sobrescribe_y_revierte_toda_la_carga(self):
        ajeno = Persona.objects.create_user(username='seed_trabajador', rut='12345678-5', email='ajeno@example.invalid')
        antes = foto()
        with self.assertRaises(CommandError):
            cargar(entorno_prueba())
        self.assertTrue(antes == foto())
        self.assertEqual(Persona.objects.get(pk=ajeno.pk).email, 'ajeno@example.invalid')

    def test_colision_de_terreno_revierte_cuentas_y_conserva_registro_ajeno(self):
        ajeno = Persona.objects.create_user(username='administrador_real', rut='12345678-5', email='otro@example.invalid')
        Terreno.objects.create(nombre='SC-SEED-001 Condominio Los Aromos', administrador=ajeno)
        antes = foto()
        with self.assertRaises(CommandError):
            cargar(entorno_prueba())
        self.assertTrue(antes == foto())

    def test_no_elimina_registros_previos(self):
        ajeno = Persona.objects.create_user(username='persona_ajena', rut='12345678-5', email='ajeno@example.invalid')
        terreno = Terreno.objects.create(nombre='Condominio existente', administrador=ajeno)
        antes = (ajeno.__dict__.copy(), terreno.__dict__.copy())
        cargar(entorno_prueba())
        self.assertEqual(Persona.objects.count(), 101)
        self.assertEqual(Terreno.objects.count(), 101)
        ajeno.refresh_from_db()
        terreno.refresh_from_db()
        for campo in ('username', 'email', 'password', 'rut'):
            self.assertEqual(getattr(ajeno, campo), antes[0][campo])
        self.assertEqual(terreno.nombre, antes[1]['nombre'])


class SeedEscenariosTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.entorno = entorno_prueba()
        cls.salida = cargar(cls.entorno)

    def setUp(self):
        cache.clear()
        self.client = APIClient()
        self.admin = Persona.objects.get(username='seed_admin')
        self.otro_admin = Persona.objects.get(username='seed_admin_otro')
        self.propietario = Persona.objects.get(username='seed_propietario_admin')
        self.trabajador = Persona.objects.get(username='seed_trabajador')
        self.punto = PuntosAcceso.objects.get(nombre__startswith='SC-SEED-001 ')
        self.puerta = PuntosAcceso.objects.get(nombre__startswith='SC-SEED-002 ')

    def invitacion(self, escenario):
        return Invitacion.objects.get(nombre_invitado__endswith=f'[SC-SEED-{escenario}]')

    def test_cien_por_maestro_roles_y_relaciones_generadas_validas(self):
        for modelo in (Persona, Terreno, Vivienda, PuntosAcceso):
            self.assertEqual(modelo.objects.count(), 100)
        self.assertEqual(self.punto.terreno_id, self.puerta.terreno_id)
        self.assertEqual(set(PersonaVivienda.objects.values_list('rol', flat=True)), set(PersonaVivienda.Rol.values))
        self.assertTrue(all(v == 1 for v in PersonaVivienda.objects.values_list('vinculo_activo', flat=True)))
        self.assertFalse(self.trabajador.vinculos_vivienda.exists())
        self.assertTrue(TrabajadorTerreno.objects.filter(persona=self.trabajador, terreno=self.punto.terreno).exists())
        self.assertTrue(AutorizacionAcceso.objects.filter(persona=self.propietario, punto_acceso=self.punto).exists())
        self.assertFalse(AutorizacionAcceso.objects.filter(persona=self.propietario, punto_acceso=self.puerta).exists())

    def test_dos_ejecuciones_conservan_todos_los_registros_y_secretos(self):
        antes = foto()
        segunda = cargar(entorno_prueba())
        self.assertTrue(antes == foto(), 'La segunda ejecución alteró registros o generó duplicados.')
        self.assertNotRegex(segunda, r'creados=[1-9]')
        self.assertIn('users.Persona: creados=0, existentes=100', segunda)
        self.assertIn('logs.RegistroAcceso: creados=0, existentes=38', segunda)

    def test_password_hash_lector_y_salida_sin_secretos(self):
        lector = DispositivoLector.objects.get(nombre='SC-SEED Lector portón vehicular')
        from django.contrib.auth.hashers import check_password
        self.assertTrue(self.propietario.check_password(self.entorno['SMARTC_SEED_PASSWORD']))
        self.assertTrue(check_password(self.entorno['SMARTC_SEED_READER_KEY'], lector.clave_hash))
        self.assertNotIn(self.entorno['SMARTC_SEED_PASSWORD'], self.salida)
        self.assertNotIn(self.entorno['SMARTC_SEED_READER_KEY'], self.salida)
        for codigo in Invitacion.objects.values_list('codigo_qr', flat=True):
            self.assertNotIn(codigo, self.salida)
        self.assertEqual(Persona.objects.filter(username__startswith='seed_').count(), 100)
        self.assertFalse(Persona.objects.get(username='seed_persona_010').has_usable_password())

    def test_repetir_no_reactiva_autorizaciones_tarjetas_ni_invitaciones(self):
        AutorizacionAcceso.objects.filter(persona=self.propietario).update(estado=False)
        CredencialRFID.objects.filter(uid='SC-SEED-RFID-ACTIVA').update(estado=False)
        qr = self.invitacion('ajustable')
        qr.revocada_en = timezone.now()
        qr.save(update_fields=['revocada_en'])
        self.propietario.set_password(secrets.token_urlsafe(40))
        self.propietario.save()
        antes = foto()
        cargar(self.entorno)
        self.assertTrue(antes == foto())

    def test_uid_permitido_y_bloqueado_identifican_titular(self):
        lector = DispositivoLector.objects.get(nombre='SC-SEED Lector portón vehicular')
        self.client.credentials(HTTP_AUTHORIZATION=f"Device {lector.pk}:{self.entorno['SMARTC_SEED_READER_KEY']}")
        for uid, esperado in [('SC-SEED-RFID-ACTIVA', 'PERMITIDO'), ('SC-SEED-RFID-BLOQUEADA', 'DENEGADO')]:
            respuesta = self.client.post('/api/accesos/uid/', {'uid': uid, 'acceso': self.punto.pk}, format='json')
            self.assertEqual(respuesta.status_code, 201)
            self.assertEqual(respuesta.data['resultado'], esperado)
            self.assertEqual(RegistroAcceso.objects.get(pk=respuesta.data['id']).medio, 'uid')

    def test_login_jwt_movil_y_ordenamiento_paginado(self):
        login = self.client.post('/api/token/', {'username': self.propietario.username,
            'password': self.entorno['SMARTC_SEED_PASSWORD']}, format='json')
        self.assertEqual(login.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
        for punto, esperado in [(self.punto, 'PERMITIDO'), (self.puerta, 'DENEGADO')]:
            respuesta = self.client.post('/api/accesos/movil/', {'acceso': punto.pk}, format='json')
            self.assertEqual(respuesta.status_code, 201)
            self.assertEqual(respuesta.data['resultado'], esperado)
        primera = self.client.get('/api/historial/?ordering=fecha&page_size=10').data
        segunda = self.client.get('/api/historial/?ordering=fecha&page_size=10&page=2').data
        descendente = self.client.get('/api/historial/?ordering=-fecha&page_size=10').data
        self.assertIsNotNone(primera['next'])
        self.assertFalse({r['id'] for r in primera['results']} & {r['id'] for r in segunda['results']})
        self.assertNotEqual(primera['results'][0]['id'], descendente['results'][0]['id'])

    def test_qr_vigente_segundo_canje_vencida_revocada_y_otra_puerta(self):
        qr = self.invitacion('vigente')
        datos = {'codigo_qr': qr.codigo_qr, 'acceso': self.punto.pk}
        self.assertEqual(self.client.post('/api/accesos/invitacion/', datos).data['resultado'], 'permitido')
        self.assertEqual(self.client.post('/api/accesos/invitacion/', datos).data['resultado'], 'denegado')
        for escenario in ('vencida', 'revocada', 'utilizada'):
            datos['codigo_qr'] = self.invitacion(escenario).codigo_qr
            respuesta = self.client.post('/api/accesos/invitacion/', datos)
            self.assertEqual(respuesta.status_code, 201)
            self.assertEqual(respuesta.data['resultado'], 'denegado')
        qr = self.invitacion('puerta_incorrecta')
        respuesta = self.client.post('/api/accesos/invitacion/', {'codigo_qr': qr.codigo_qr, 'acceso': self.puerta.pk})
        self.assertEqual(respuesta.data['resultado'], 'denegado')
        qr.refresh_from_db()
        self.assertIsNone(qr.utilizada_en)

    def test_creacion_y_duracion_qr_solo_con_autoridad_y_auditoria(self):
        self.client.force_authenticate(self.propietario)
        respuesta = self.client.post('/api/invitaciones/', {'nombre_invitado': 'Francisca Herrera', 'acceso': self.punto.pk})
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.data['duracion_minutos'], 30)
        qr = self.invitacion('ajustable')
        url = f'/api/invitaciones/{qr.pk}/duracion/'
        self.assertEqual(self.client.patch(url, {'duracion_minutos': 60}).status_code, 403)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.patch(url, {'duracion_minutos': 60}).status_code, 200)
        qr.refresh_from_db()
        self.assertEqual(qr.vence_en - qr.emitida_en, timedelta(minutes=60))
        self.assertEqual(qr.cambios_duracion.get().actor_id, self.admin.pk)
        for rol in ('propietario', 'arrendatario', 'conviviente', 'trabajador', 'operador'):
            self.client.force_authenticate(Persona.objects.get(username=f'seed_{rol}'))
            self.assertEqual(self.client.post('/api/invitaciones/', {'nombre_invitado': 'Francisca Herrera', 'acceso': self.punto.pk}).status_code, 403)

    def test_operador_consulta_su_ambito_sin_gestion_administrativa(self):
        operador = Persona.objects.get(username='seed_operador')
        self.assertEqual(Credencial.objects.get(persona=operador).tipo, 'OPERADOR')
        self.client.force_authenticate(operador)
        ids = [r['id'] for r in self.client.get('/api/acceso/').data['results']]
        self.assertIn(self.punto.pk, ids)
        self.assertIn(self.puerta.pk, ids)
        ajeno = PuntosAcceso.objects.get(nombre__startswith='SC-SEED-010 ')
        self.assertEqual(self.client.get(f'/api/acceso/{ajeno.pk}/').status_code, 404)
        self.assertEqual(self.client.post('/api/acceso/', {'nombre': 'Acceso indebido', 'terreno': self.punto.terreno_id, 'tipo': 'PEATONAL'}).status_code, 403)

    def test_convive_con_seed_demo_sin_duplicar_ni_alterar_datos_historicos(self):
        call_command('seed_demo', password=secrets.token_urlsafe(40), stdout=StringIO())
        antes = foto()
        cargar(self.entorno)
        self.assertTrue(antes == foto())
        for modelo in (Persona, Terreno, Vivienda, PuntosAcceso):
            self.assertEqual(modelo.objects.count(), 200)
