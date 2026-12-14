from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APITestCase

from access_control.models import AutorizacionAcceso, PuntosAcceso
from logs.models import RegistroAcceso
from properties.models import PersonaVivienda, Terreno, TrabajadorTerreno, Vivienda
from users.models import Credencial, Persona


class OperacionHistorialTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Persona.objects.create_user(username='admin', email='admin@example.com', rut='1')
        Credencial.objects.create(persona=cls.admin, tipo='ADMINISTRADOR')
        cls.residente = Persona.objects.create_user(username='residente', email='residente@example.com', rut='2')
        cls.trabajador = Persona.objects.create_user(username='trabajador', email='trabajador@example.com', rut='3')
        cls.otro_admin = Persona.objects.create_user(username='otro_admin', email='otro@example.com', rut='4')
        Credencial.objects.create(persona=cls.otro_admin, tipo='ADMINISTRADOR')
        cls.terreno = Terreno.objects.create(nombre='Terreno', ubicacion='Santiago', administrador=cls.admin)
        cls.otro_terreno = Terreno.objects.create(nombre='Ajeno', ubicacion='Talca', administrador=cls.otro_admin)
        cls.punto = PuntosAcceso.objects.create(terreno=cls.terreno, nombre='Puerta', tipo='PEATONAL')
        cls.otro_punto = PuntosAcceso.objects.create(terreno=cls.otro_terreno, nombre='Otra', tipo='PEATONAL')
        cls.vivienda = Vivienda.objects.create(terreno=cls.terreno, nombre='Casa', numero='1', tipo='Casa')
        PersonaVivienda.objects.create(
            persona=cls.residente, vivienda=cls.vivienda, rol='PROPIETARIO_ADMINISTRADOR',
        )
        ahora = timezone.now()
        cls.autorizacion = AutorizacionAcceso.objects.create(
            persona=cls.residente, punto_acceso=cls.punto,
            fecha_inicio=ahora - timedelta(days=1), fecha_fin=ahora + timedelta(days=1),
        )

    def setUp(self):
        self.client.force_authenticate(self.residente)
        self.url = '/api/intentos-acceso/'

    def operar(self, punto=None):
        respuesta = self.client.post(self.url, {'acceso': (punto or self.punto).pk}, format='json')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        return respuesta

    def test_autorizado_permitido_y_residente_sin_permiso_denegado(self):
        self.assertEqual(self.operar().data['resultado'], 'PERMITIDO')
        self.autorizacion.estado = False
        self.autorizacion.save()
        respuesta = self.operar()
        self.assertEqual(respuesta.data['resultado'], 'DENEGADO')
        self.assertTrue(respuesta.data['motivo'])
        self.assertEqual(RegistroAcceso.objects.count(), 2)
        self.assertEqual(respuesta.data['persona'], self.residente.pk)
        self.assertEqual(respuesta.data['acceso'], self.punto.pk)

    def test_punto_y_terreno_inactivos_guardan_denegacion(self):
        for objeto in [self.punto, self.terreno]:
            objeto.estado = False
            objeto.save()
            self.assertEqual(self.operar().data['resultado'], 'DENEGADO')
            objeto.estado = True
            objeto.save()

    def test_autorizacion_vencida_y_futura_no_permiten(self):
        ahora = timezone.now()
        for inicio, fin in [(ahora - timedelta(days=2), ahora - timedelta(days=1)),
                            (ahora + timedelta(days=1), ahora + timedelta(days=2))]:
            AutorizacionAcceso.objects.filter(pk=self.autorizacion.pk).update(fecha_inicio=inicio, fecha_fin=fin)
            self.assertEqual(self.operar().data['resultado'], 'DENEGADO')

    def test_autorizacion_no_se_extiende_a_otro_punto_del_mismo_terreno(self):
        otro = PuntosAcceso.objects.create(terreno=self.terreno, nombre='Privado', tipo='PEATONAL')
        self.assertEqual(self.operar(otro).data['resultado'], 'DENEGADO')

    def test_trabajador_autorizado_sin_vivienda(self):
        ahora = timezone.now()
        TrabajadorTerreno.objects.create(
            persona=self.trabajador, terreno=self.terreno, cargo='Mantención',
            fecha_inicio=ahora - timedelta(days=1), fecha_fin=ahora + timedelta(days=1),
        )
        AutorizacionAcceso.objects.create(
            persona=self.trabajador, punto_acceso=self.punto,
            fecha_inicio=ahora - timedelta(days=1), fecha_fin=ahora + timedelta(days=1),
        )
        self.assertFalse(PersonaVivienda.objects.filter(persona=self.trabajador).exists())
        self.client.force_authenticate(self.trabajador)
        self.assertEqual(self.operar().data['resultado'], 'PERMITIDO')

    def test_ser_trabajador_sin_autorizacion_no_basta(self):
        self.client.force_authenticate(self.trabajador)
        self.assertEqual(self.operar().data['resultado'], 'DENEGADO')

    def test_nadie_puede_enviar_persona_resultado_fecha_ni_motivo(self):
        for usuario in [self.residente, self.admin]:
            self.client.force_authenticate(usuario)
            for campo, valor in [('persona', self.trabajador.pk), ('resultado', 'PERMITIDO'),
                                 ('fecha', timezone.now().isoformat()), ('motivo', 'Forzado')]:
                respuesta = self.client.post(self.url, {'acceso': self.punto.pk, campo: valor}, format='json')
                self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(RegistroAcceso.objects.exists())

    def test_solicitudes_invalidas_no_generan_intentos(self):
        for datos in [{}, {'acceso': 'abc'}, {'acceso': 0}, {'acceso': None}]:
            self.assertEqual(self.client.post(self.url, datos, format='json').status_code, 400)
        self.assertEqual(self.client.post(self.url, {'acceso': 999999}, format='json').status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post(self.url, {'acceso': self.punto.pk}, format='json').status_code, 401)
        self.assertEqual(self.client.get(self.url).status_code, 401)
        self.assertFalse(RegistroAcceso.objects.exists())

    def crear_historial(self):
        propio = self.operar().data['id']
        self.client.force_authenticate(self.trabajador)
        ajeno = self.operar().data['id']
        fuera = self.operar(self.otro_punto).data['id']
        self.client.force_authenticate(self.residente)
        return propio, ajeno, fuera

    def test_propietario_administrador_no_consulta_todo_el_terreno(self):
        propio, ajeno, _ = self.crear_historial()
        respuesta = self.client.get(self.url)
        self.assertEqual([r['id'] for r in respuesta.data['results']], [propio])
        self.assertEqual(self.client.get(f'{self.url}{ajeno}/').status_code, 403)
        self.assertEqual(self.client.get(self.url, {'persona': self.trabajador.pk}).data['count'], 0)

    def test_admin_solo_sus_terrenos_y_filtros_no_amplian_alcance(self):
        propio, ajeno, fuera = self.crear_historial()
        self.client.force_authenticate(self.admin)
        respuesta = self.client.get(self.url)
        self.assertEqual({r['id'] for r in respuesta.data['results']}, {propio, ajeno})
        self.assertEqual(self.client.get(f'{self.url}{fuera}/').status_code, 403)
        self.assertEqual(self.client.get(self.url, {'terreno': self.otro_terreno.pk}).data['count'], 0)
        self.client.force_authenticate(self.otro_admin)
        self.assertEqual([r['id'] for r in self.client.get(self.url).data['results']], [fuera])

    def test_filtros_combinados_y_limites_inclusivos(self):
        propio, _, _ = self.crear_historial()
        registro = RegistroAcceso.objects.get(pk=propio)
        self.client.force_authenticate(self.admin)
        filtros = {'persona': self.residente.pk, 'acceso': self.punto.pk, 'terreno': self.terreno.pk,
                   'resultado': 'permitido', 'desde': registro.fecha.isoformat(), 'hasta': registro.fecha.isoformat()}
        respuesta = self.client.get(self.url, filtros)
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual([r['id'] for r in respuesta.data['results']], [propio])
        filtros['resultado'] = 'denegado'
        self.assertEqual(self.client.get(self.url, filtros).data['count'], 0)

    def test_orden_por_fecha_e_id_y_dos_paginas_de_diez(self):
        ids = [self.operar().data['id'] for _ in range(12)]
        RegistroAcceso.objects.update(fecha=timezone.now())
        primera = self.client.get(self.url).data
        segunda = self.client.get(self.url, {'page': 2}).data
        self.assertEqual(primera['count'], 12)
        self.assertIsNotNone(primera['next'])
        self.assertEqual([r['id'] for r in primera['results']], list(reversed(ids))[:10])
        self.assertEqual([r['id'] for r in segunda['results']], list(reversed(ids))[10:])

    def test_filtros_invalidos_devuelven_400(self):
        for parametros in [{'persona': 'abc'}, {'acceso': 0}, {'resultado': 'OTRO'}, {'desde': 'ayer'},
                           {'desde': '2026-12-03T00:00:00Z', 'hasta': '2026-12-01T00:00:00Z'}]:
            self.assertEqual(self.client.get(self.url, parametros).status_code, 400)

    def test_historial_inmutable_y_referencias_protegidas(self):
        propio = self.operar().data['id']
        for usuario in [self.residente, self.admin]:
            self.client.force_authenticate(usuario)
            url = f'{self.url}{propio}/'
            self.assertEqual(self.client.patch(url, {'resultado': 'DENEGADO'}).status_code, 405)
            self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertEqual(self.client.delete(f'/api/acceso/{self.punto.pk}/').status_code, 409)
        self.assertEqual(RegistroAcceso.objects.count(), 1)

    def test_autorizaciones_permisos_y_validacion(self):
        self.client.force_authenticate(self.trabajador)
        self.assertEqual(self.client.get('/api/autorizaciones/').data['results'], [])
        self.assertEqual(self.client.post('/api/autorizaciones/', {}).status_code, 403)
        self.client.force_authenticate(self.admin)
        url = f'/api/autorizaciones/{self.autorizacion.pk}/'
        self.assertEqual(self.client.patch(url, {'fecha_fin': self.autorizacion.fecha_inicio.isoformat()}, format='json').status_code, 400)
        self.assertEqual(self.client.patch(url, {'estado': False}, format='json').status_code, 200)

    def test_intervalo_autorizacion_protegido_en_bd(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            AutorizacionAcceso.objects.filter(pk=self.autorizacion.pk).update(fecha_fin=self.autorizacion.fecha_inicio)


class SemillasTests(TestCase):
    def test_cien_por_maestro_escenarios_y_repeticion_sin_duplicados(self):
        call_command('seed_demo', stdout=StringIO())
        modelos = [Persona, Credencial, Terreno, Vivienda, PersonaVivienda,
                   TrabajadorTerreno, PuntosAcceso, AutorizacionAcceso, RegistroAcceso]
        antes = [modelo.objects.count() for modelo in modelos]
        for modelo in [Persona, Terreno, Vivienda, PuntosAcceso]:
            self.assertEqual(modelo.objects.count(), 100)
        call_command('seed_demo', password='OtraClaveSegura-2026!', stdout=StringIO())
        self.assertEqual(antes, [modelo.objects.count() for modelo in modelos])
        self.assertTrue(Persona.objects.get(username='demo_admin').check_password('DemoSmartC-2026!'))
        trabajador = Persona.objects.get(username='e.hidalgo')
        self.assertFalse(PersonaVivienda.objects.filter(persona=trabajador).exists())
        self.assertTrue(RegistroAcceso.objects.filter(persona=trabajador, resultado='PERMITIDO').exists())
        self.assertEqual(set(RegistroAcceso.objects.values_list('resultado', flat=True)), {'PERMITIDO', 'DENEGADO'})
        self.assertGreater(RegistroAcceso.objects.filter(punto_acceso__terreno__administrador__username='demo_admin').count(), 10)
