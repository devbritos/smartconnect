from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from properties.models import Terreno
from users.models import Credencial, Persona

from .models import PuntosAcceso


class PuntoAccesoAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        administrador = Persona.objects.create_user(
            username='administrador', email='admin@example.com', rut='12345678-9',
        )
        cls.administrador = administrador
        Credencial.objects.create(persona=administrador, tipo=Credencial.TIPO_ADMINISTRADOR)
        cls.terreno = Terreno.objects.create(
            nombre='Terreno principal', ubicacion='Santiago',
            administrador=administrador,
        )
        cls.otro_terreno = Terreno.objects.create(
            nombre='Otro terreno', ubicacion='Rancagua',
            administrador=administrador,
        )

    def setUp(self):
        self.client.force_authenticate(user=self.administrador)
        self.datos = {
            'terreno': self.terreno.pk, 'nombre': 'Entrada principal',
            'tipo': 'Porton', 'estado': True,
        }
        self.punto = PuntosAcceso.objects.create(
            **{**self.datos, 'terreno': self.terreno},
        )
        self.lista_url = reverse('acceso-list')
        self.detalle_url = reverse('acceso-detail', args=[self.punto.pk])

    def test_listar_y_consultar_puntos_de_acceso(self):
        self.assertEqual(self.lista_url, '/api/acceso/')
        self.assertEqual(self.detalle_url, f'/api/acceso/{self.punto.pk}/')
        respuesta = self.client.get(self.lista_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data['results'], [{'id': self.punto.pk, **self.datos}])
        respuesta = self.client.get(self.detalle_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data, {'id': self.punto.pk, **self.datos})

    def test_crear_punto_de_acceso(self):
        datos = {**self.datos, 'nombre': 'Entrada secundaria'}
        respuesta = self.client.post(self.lista_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        punto = PuntosAcceso.objects.get(pk=respuesta.data['id'])
        self.assertEqual(punto.nombre, datos['nombre'])
        self.assertEqual(punto.terreno, self.terreno)

    def test_actualizar_punto_de_acceso_completo(self):
        datos = {
            'terreno': self.otro_terreno.pk, 'nombre': 'Acceso peatonal',
            'tipo': 'Puerta', 'estado': False,
        }
        respuesta = self.client.put(self.detalle_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.punto.refresh_from_db()
        for campo, valor in datos.items():
            atributo = 'terreno_id' if campo == 'terreno' else campo
            self.assertEqual(getattr(self.punto, atributo), valor)

    def test_actualizar_punto_de_acceso_parcial(self):
        respuesta = self.client.patch(
            self.detalle_url, {'estado': False}, format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.punto.refresh_from_db()
        self.assertFalse(self.punto.estado)
        self.assertEqual(self.punto.nombre, self.datos['nombre'])

    def test_eliminar_punto_de_acceso(self):
        respuesta = self.client.delete(self.detalle_url)
        self.assertEqual(respuesta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(PuntosAcceso.objects.filter(pk=self.punto.pk).exists())
        self.assertTrue(Terreno.objects.filter(pk=self.terreno.pk).exists())
        self.assertEqual(
            self.client.get(self.detalle_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_validar_campos_obligatorios_y_terreno(self):
        respuesta = self.client.post(self.lista_url, {}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ['terreno', 'nombre', 'tipo']:
            self.assertIn(campo, respuesta.data)
        self.assertEqual(str(respuesta.data['nombre'][0]), 'Este campo es requerido.')
        datos = {**self.datos, 'terreno': self.otro_terreno.pk + 1000}
        respuesta = self.client.post(self.lista_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('terreno', respuesta.data)
        self.assertEqual(PuntosAcceso.objects.count(), 1)
