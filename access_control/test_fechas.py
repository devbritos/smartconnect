from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from rest_framework.test import APITestCase

from access_control.models import AutorizacionAcceso, PuntosAcceso
from access_control.services import registrar_acceso
from properties.models import Terreno
from users.models import Credencial, Persona


class FechasAutorizacionTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.persona = Persona.objects.create_user(username='admin_fechas', email='fechas@example.com', rut='fechas')
        Credencial.objects.create(persona=cls.persona, tipo='ADMINISTRADOR')
        terreno = Terreno.objects.create(nombre='Fechas', ubicacion='Santiago', administrador=cls.persona)
        cls.punto = PuntosAcceso.objects.create(nombre='Puerta', terreno=terreno, tipo='PEATONAL')

    def setUp(self):
        self.client.force_authenticate(self.persona)
        self.datos = {'persona': self.persona.pk, 'punto_acceso': self.punto.pk,
                      'fecha_inicio': '2026-12-03', 'fecha_fin': '2026-12-03', 'estado': True}

    def test_mismo_dia_cubre_dia_completo_en_santiago(self):
        respuesta = self.client.post('/api/autorizaciones/', self.datos, format='json')
        self.assertEqual(respuesta.status_code, 201, respuesta.data)
        self.assertEqual(respuesta.data['fecha_inicio'], '2026-12-03')
        self.assertEqual(respuesta.data['fecha_fin'], '2026-12-03')
        zona = ZoneInfo('America/Santiago')
        for instante, esperado in [
            (datetime(2026, 12, 2, 23, 59, 59, tzinfo=zona), 'DENEGADO'),
            (datetime(2026, 12, 3, 0, 0, tzinfo=zona), 'PERMITIDO'),
            (datetime(2026, 12, 3, 23, 59, 59, 999999, tzinfo=zona), 'PERMITIDO'),
            (datetime(2026, 12, 4, 0, 0, tzinfo=zona), 'DENEGADO'),
        ]:
            with patch('access_control.services.timezone.now', return_value=instante):
                registro = registrar_acceso(persona=self.persona, punto=self.punto)
                self.assertEqual(registro.resultado, esperado)

    def test_rechaza_horas_fechas_invalidas_y_rango_invertido(self):
        for cambios in [{'fecha_inicio': '2026-12-03T00:00:00-03:00'},
                        {'fecha_fin': '2026-02-30'}, {'fecha_fin': '2026-12-02'}]:
            respuesta = self.client.post('/api/autorizaciones/', self.datos | cambios, format='json')
            self.assertEqual(respuesta.status_code, 400)
        self.assertFalse(AutorizacionAcceso.objects.exists())

    def test_patch_de_fecha_y_consulta(self):
        respuesta = self.client.post('/api/autorizaciones/', self.datos, format='json')
        url = f'/api/autorizaciones/{respuesta.data["id"]}/'
        respuesta = self.client.patch(url, {'fecha_fin': '2026-12-31'}, format='json')
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(self.client.get(url).data['fecha_fin'], '2026-12-31')
