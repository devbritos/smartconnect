from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor

from django.contrib.auth.hashers import make_password
from django.core.cache import cache
from django.db import close_old_connections
from django.test import override_settings, TransactionTestCase, skipUnlessDBFeature
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient

from properties.models import Terreno, Vivienda, PersonaVivienda
from users.models import Persona, Credencial
from logs.models import RegistroAcceso
from .models import AutorizacionAcceso, PuntosAcceso, Invitacion, CredencialRFID, DispositivoLector, CambioDuracion
from .services import canjear_invitacion


class EVA4Tests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Persona.objects.create_user(username='admin', rut='1', email='admin@test.cl')
        cls.otro = Persona.objects.create_user(username='otro', rut='2', email='otro@test.cl')
        cls.residente = Persona.objects.create_user(username='residente', rut='3', email='residente@test.cl')
        cls.trabajador = Persona.objects.create_user(username='trabajador', rut='4', email='trabajador@test.cl')
        Credencial.objects.create(persona=cls.admin, tipo='ADMINISTRADOR')
        Credencial.objects.create(persona=cls.otro, tipo='ADMINISTRADOR')
        cls.terreno = Terreno.objects.create(nombre='Terreno principal', administrador=cls.admin)
        cls.ajeno = Terreno.objects.create(nombre='Terreno ajeno', administrador=cls.otro)
        cls.punto = PuntosAcceso.objects.create(terreno=cls.terreno, nombre='Portón principal')
        cls.puerta = PuntosAcceso.objects.create(terreno=cls.terreno, nombre='Puerta peatonal')
        cls.punto_ajeno = PuntosAcceso.objects.create(terreno=cls.ajeno, nombre='Portón ajeno')
        cls.vivienda = Vivienda.objects.create(terreno=cls.terreno, nombre='Casa principal')
        PersonaVivienda.objects.create(persona=cls.residente, vivienda=cls.vivienda, rol='PROPIETARIO_ADMINISTRADOR')
        for persona in (cls.residente, cls.trabajador):
            AutorizacionAcceso.objects.create(persona=persona, punto_acceso=cls.punto,
                fecha_inicio=timezone.now()-timedelta(days=1), fecha_fin=timezone.now()+timedelta(days=1))
        cls.tarjeta = CredencialRFID.objects.create(persona=cls.trabajador, uid='UID-TRABAJADOR')
        cls.lector = DispositivoLector.objects.create(nombre='Lector simulado', acceso=cls.punto,
                                                    clave_hash=make_password('clave-dispositivo-de-prueba'))

    def setUp(self):
        cache.clear()

    def invitar(self, persona=None):
        self.client.force_authenticate(persona or self.residente)
        respuesta = self.client.post('/api/invitaciones/', {'nombre_invitado': 'Camila Soto', 'acceso': self.punto.pk}, format='json')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        return respuesta.data

    def canjear(self, invitacion, acceso=None):
        cliente = APIClient()
        return cliente.post('/api/accesos/invitacion/', {
            'codigo_qr': invitacion['codigo_qr'], 'acceso': acceso or self.punto.pk,
        }, format='json')

    def test_movil_permitido_denegado_y_trabajador_sin_vivienda(self):
        self.client.force_authenticate(self.trabajador)
        self.assertFalse(self.trabajador.vinculos_vivienda.exists())
        for acceso, resultado in [(self.punto, 'PERMITIDO'), (self.puerta, 'DENEGADO')]:
            respuesta = self.client.post('/api/accesos/movil/', {'acceso': acceso.pk}, format='json')
            self.assertEqual(respuesta.status_code, 201)
            registro = RegistroAcceso.objects.get(pk=respuesta.data['id'])
            self.assertEqual((registro.resultado, registro.medio, registro.persona), (resultado, 'movil', self.trabajador))

    def test_uid_permitido_bloqueado_y_desconocido_persisten(self):
        self.client.credentials(HTTP_AUTHORIZATION=f'Device {self.lector.pk}:clave-dispositivo-de-prueba')
        for uid, activa, resultado in [('UID-TRABAJADOR', True, 'PERMITIDO'), ('UID-TRABAJADOR', False, 'DENEGADO'), ('DESCONOCIDO', True, 'DENEGADO')]:
            CredencialRFID.objects.filter(pk=self.tarjeta.pk).update(estado=activa)
            respuesta = self.client.post('/api/accesos/uid/', {'uid': uid, 'acceso': self.punto.pk}, format='json')
            self.assertEqual(respuesta.status_code, 201, respuesta.data)
            registro = RegistroAcceso.objects.get(pk=respuesta.data['id'])
            self.assertEqual((registro.resultado, registro.medio), (resultado, 'uid'))
            self.assertEqual(registro.persona, self.trabajador if uid == 'UID-TRABAJADOR' else None)

    def test_uid_no_acepta_jwt_ni_lector_de_otra_puerta(self):
        for credencial in ['', 'Bearer token-residente']:
            self.client.credentials(HTTP_AUTHORIZATION=credencial)
            self.assertEqual(self.client.post('/api/accesos/uid/', {'uid': self.tarjeta.uid, 'acceso': self.punto.pk}).status_code, 401)
        self.client.credentials(HTTP_AUTHORIZATION=f'Device {self.lector.pk}:clave-dispositivo-de-prueba')
        self.assertEqual(self.client.post('/api/accesos/uid/', {'uid': self.tarjeta.uid, 'acceso': self.puerta.pk}).status_code, 403)
        self.assertEqual(RegistroAcceso.objects.count(), 0)

    def test_qr_uso_unico_persistencia_y_privacidad(self):
        invitacion = self.invitar()
        primera = self.canjear(invitacion)
        segunda = self.canjear(invitacion)
        self.assertEqual(primera.status_code, 201)
        self.assertEqual(primera.data['resultado'], 'permitido')
        self.assertEqual(segunda.data['resultado'], 'denegado')
        self.assertNotIn('persona', segunda.data)
        registro = RegistroAcceso.objects.get(pk=primera.data['intento_id'])
        self.assertEqual((registro.solicitante, registro.nombre_invitado, registro.medio), (self.residente, 'Camila Soto', 'qr'))
        self.assertIsNone(registro.persona)
        historial = self.client.get('/api/historial/').data['results']
        self.assertNotIn(invitacion['codigo_qr'], str(historial))

    def test_qr_puerta_incorrecta_no_consume(self):
        invitacion = self.invitar()
        self.assertEqual(self.canjear(invitacion, self.puerta.pk).data['resultado'], 'denegado')
        self.assertIsNone(Invitacion.objects.get(pk=invitacion['id']).utilizada_en)
        self.assertEqual(self.canjear(invitacion).data['resultado'], 'permitido')

    def test_qr_desconocido_registra_sin_persona(self):
        respuesta = self.canjear({'codigo_qr': 'codigo-inexistente'})
        self.assertEqual(respuesta.status_code, 201)
        self.assertEqual(respuesta.data['resultado'], 'denegado')
        registro = RegistroAcceso.objects.get(pk=respuesta.data['intento_id'])
        self.assertIsNone(registro.persona)
        self.assertIsNone(registro.invitacion)
        self.assertNotIn('persona', respuesta.data)

    def test_vencida_revocada_y_no_reactivacion(self):
        for estado in ('vencida', 'revocada', 'utilizada'):
            invitacion = self.invitar()
            cambios = { {'vencida': 'vence_en', 'revocada': 'revocada_en', 'utilizada': 'utilizada_en'}[estado]: timezone.now()-timedelta(minutes=1)}
            Invitacion.objects.filter(pk=invitacion['id']).update(**cambios)
            self.assertEqual(self.canjear(invitacion).data['resultado'], 'denegado')
            self.client.force_authenticate(self.admin)
            self.assertEqual(self.client.patch(f"/api/invitaciones/{invitacion['id']}/duracion/", {'duracion_minutos': 90}).status_code, 400)

    def test_duracion_predeterminada_ajuste_y_auditoria(self):
        anterior = self.invitar()
        invitacion = Invitacion.objects.get(pk=anterior['id'])
        self.assertEqual(invitacion.vence_en - invitacion.emitida_en, timedelta(minutes=30))
        self.client.force_authenticate(self.admin)
        respuesta = self.client.patch(f'/api/terrenos/{self.terreno.pk}/duracion-invitaciones/', {'duracion_minutos': 60})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        nueva = self.invitar()
        self.assertEqual(nueva['duracion_minutos'], 60)
        invitacion.refresh_from_db()
        self.assertEqual(invitacion.duracion_minutos, 30)
        self.client.force_authenticate(self.admin)
        respuesta = self.client.patch(f"/api/invitaciones/{anterior['id']}/duracion/", {'duracion_minutos': 90})
        self.assertEqual(respuesta.status_code, 200, respuesta.data)
        invitacion.refresh_from_db()
        self.assertEqual(invitacion.vence_en-invitacion.emitida_en, timedelta(minutes=90))
        self.assertEqual(invitacion.codigo_qr, anterior['codigo_qr'])
        self.assertEqual(CambioDuracion.objects.count(), 2)
        self.assertEqual(self.canjear(anterior).data['resultado'], 'permitido')

    def test_duracion_invalida_y_sin_permiso(self):
        invitacion = self.invitar()
        url = f"/api/invitaciones/{invitacion['id']}/duracion/"
        self.assertEqual(self.client.patch(url, {'duracion_minutos': 60}).status_code, 403)
        self.client.force_authenticate(self.admin)
        for duracion in (0, -1, 1441):
            self.assertEqual(self.client.patch(url, {'duracion_minutos': duracion}).status_code, 400)
        self.assertEqual(CambioDuracion.objects.count(), 0)

    def test_no_se_impone_duracion_ni_se_invita_sin_autoridad(self):
        self.client.force_authenticate(self.residente)
        datos = {'nombre_invitado': 'Camila Soto', 'acceso': self.punto.pk}
        self.assertEqual(self.client.post('/api/invitaciones/', {**datos, 'duracion_minutos': 500}).status_code, 400)
        self.assertEqual(self.client.post('/api/invitaciones/', {**datos, 'acceso': self.puerta.pk}).status_code, 403)
        PersonaVivienda.objects.filter(persona=self.residente).update(rol='ARRENDATARIO')
        self.assertEqual(self.client.post('/api/invitaciones/', datos).status_code, 403)
        self.client.force_authenticate(self.trabajador)
        self.assertEqual(self.client.post('/api/invitaciones/', datos).status_code, 403)

    def test_qr_imagen_y_detalle_solo_solicitante_o_admin_del_terreno(self):
        invitacion = self.invitar()
        qr = f"/api/invitaciones/{invitacion['id']}/qr/"
        respuesta = self.client.get(qr)
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn(b'<svg', respuesta.content)
        for usuario in (self.otro, self.trabajador):
            self.client.force_authenticate(usuario)
            self.assertEqual(self.client.get(qr).status_code, 404)
            self.assertEqual(self.client.get('/api/invitaciones/').data['count'], 0)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(qr).status_code, 200)

    def test_revocar_por_solicitante(self):
        invitacion = self.invitar()
        self.assertEqual(self.client.post(f"/api/invitaciones/{invitacion['id']}/revocar/").status_code, 200)
        self.assertEqual(self.canjear(invitacion).data['resultado'], 'denegado')

    def test_admin_no_ve_ni_modifica_otro_terreno(self):
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/terrenos/').data['count'], 1)
        self.assertEqual(self.client.get(f'/api/terrenos/{self.ajeno.pk}/').status_code, 404)
        self.assertEqual(self.client.post('/api/acceso/', {'terreno': self.ajeno.pk, 'nombre': 'Acceso ilegal', 'tipo': 'Puerta'}).status_code, 403)
        self.assertEqual(self.client.patch(f'/api/acceso/{self.punto.pk}/', {'terreno': self.ajeno.pk}).status_code, 403)

    def test_tarjetas_unicas_y_gestion_dentro_del_ambito(self):
        self.client.force_authenticate(self.admin)
        datos = {'persona': self.trabajador.pk, 'uid': 'TARJETA-NUEVA', 'estado': True}
        respuesta = self.client.post('/api/credenciales-rfid/', datos)
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(self.client.post('/api/credenciales-rfid/', datos).status_code, 400)
        self.assertEqual(self.client.patch(f"/api/credenciales-rfid/{respuesta.data['id']}/", {'estado': False}).status_code, 200)
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.get('/api/credenciales-rfid/').data['count'], 0)
        self.assertEqual(self.client.post('/api/credenciales-rfid/', {**datos, 'uid': 'TARJETA-ILEGAL'}).status_code, 403)

    def test_cuerpos_invalidos_y_sin_autenticacion_no_crean_intentos(self):
        self.assertEqual(self.client.post('/api/accesos/movil/', {'acceso': self.punto.pk}).status_code, 401)
        self.assertEqual(self.client.post('/api/accesos/invitacion/', {'acceso': self.punto.pk}).status_code, 400)
        self.client.force_authenticate(self.residente)
        self.assertEqual(self.client.post('/api/accesos/movil/', {'acceso': self.punto.pk, 'persona': self.otro.pk}).status_code, 400)
        self.assertEqual(self.client.post('/api/accesos/invitacion/', {'acceso': 99999, 'codigo_qr': 'desconocido'}).status_code, 404)
        self.assertEqual(RegistroAcceso.objects.count(), 0)

    def test_historial_no_expone_invitados_de_terrenos_ajenos(self):
        invitacion = self.invitar()
        self.canjear(invitacion)
        self.client.force_authenticate(self.otro)
        self.assertEqual(self.client.get('/api/historial/').data['count'], 0)
        self.client.force_authenticate(self.trabajador)
        self.assertEqual(self.client.get('/api/historial/').data['count'], 0)

    def test_paginacion_y_ordenamiento_estable(self):
        self.client.force_authenticate(self.admin)
        for i in range(12):
            PuntosAcceso.objects.create(terreno=self.terreno, nombre=f'Puerta {i:02}')
        asc = self.client.get('/api/acceso/?ordering=nombre&page_size=5').data
        desc = self.client.get('/api/acceso/?ordering=-nombre&page_size=5').data
        segunda = self.client.get('/api/acceso/?ordering=nombre&page_size=5&page=2').data
        self.assertEqual(len(asc['results']), 5)
        self.assertIsNotNone(asc['next'])
        self.assertNotEqual(asc['results'][0]['id'], desc['results'][0]['id'])
        self.assertFalse({r['id'] for r in asc['results']} & {r['id'] for r in segunda['results']})

    @override_settings(DEBUG=False, PROJECT_AUTHORS=['Integrante de prueba'])
    def test_info_publica_y_404_json_objeto_y_ruta(self):
        self.assertEqual(self.client.get('/api/info/').data['autor'], ['Integrante de prueba'])
        respuesta = self.client.get('/api/ruta-inexistente/')
        self.assertEqual(respuesta.status_code, 404)
        self.assertEqual(respuesta['Content-Type'], 'application/json')
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get('/api/acceso/999999/').status_code, 404)

    @override_settings(REST_FRAMEWORK={'DEFAULT_THROTTLE_RATES': {'canje_qr': '2/min'}})
    def test_canje_publico_limita_intentos(self):
        from .invitations import CanjeInvitacionView
        from rest_framework.throttling import ScopedRateThrottle
        # La tasa se fija aquí para no depender del cache de api_settings entre tests.
        class LimiteDos(ScopedRateThrottle):
            THROTTLE_RATES = {'canje_qr': '2/min'}
        from unittest.mock import patch
        with patch.object(CanjeInvitacionView, 'throttle_classes', [LimiteDos]):
            for _ in range(2):
                self.assertEqual(self.canjear({'codigo_qr': 'desconocido'}).status_code, 201)
            self.assertEqual(self.canjear({'codigo_qr': 'desconocido'}).status_code, 429)


class CanjeConcurrenteTests(TransactionTestCase):
    @skipUnlessDBFeature('has_select_for_update')
    def test_dos_canjes_simultaneos_un_solo_exito(self):
        from threading import Barrier
        admin = Persona.objects.create_user(username='admin', rut='1', email='admin@test.cl')
        terreno = Terreno.objects.create(nombre='Terreno prueba', administrador=admin)
        punto = PuntosAcceso.objects.create(nombre='Portón prueba', terreno=terreno)
        invitacion = Invitacion.objects.create(solicitante=admin, nombre_invitado='Camila Soto', acceso=punto,
            duracion_minutos=30, vence_en=timezone.now()+timedelta(minutes=30))
        barrera = Barrier(2)
        def canje():
            close_old_connections()
            try:
                puerta = PuntosAcceso.objects.select_related('terreno').get(pk=punto.pk)
                barrera.wait(timeout=10)
                return canjear_invitacion(codigo=invitacion.codigo_qr, punto=puerta)['resultado']
            finally:
                close_old_connections()
        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(lambda _: canje(), range(2)))
        self.assertCountEqual(resultados, ['permitido', 'denegado'])
        self.assertEqual(RegistroAcceso.objects.filter(resultado='PERMITIDO', invitacion=invitacion).count(), 1)
        self.assertEqual(RegistroAcceso.objects.filter(invitacion=invitacion).count(), 2)
