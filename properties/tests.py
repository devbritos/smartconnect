from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import Credencial, Persona

from .models import PersonaVivienda, Terreno, Vivienda


class ViviendaAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.administrador = Persona.objects.create_user(
            username='administrador',
            email='administrador@example.com',
            rut='12345678-9',
            first_name='Ana',
            last_name='Perez',
        )
        cls.terreno = Terreno.objects.create(
            nombre='Terreno principal',
            ubicacion='Santiago',
            administrador=cls.administrador,
        )

    def setUp(self):
        self.client.force_authenticate(user=self.administrador)
        self.credencial = Credencial.objects.create(
            persona=self.administrador, tipo=Credencial.TIPO_ADMINISTRADOR,
        )
        self.datos = {
            'terreno': self.terreno.pk,
            'nombre': 'Casa principal',
            'numero': '12A',
            'tipo': 'Casa',
            'estado': True,
        }
        self.vivienda = Vivienda.objects.create(**{
            **self.datos, 'terreno': self.terreno,
        })
        self.lista_url = reverse('vivienda-list')
        self.detalle_url = reverse('vivienda-detail', args=[self.vivienda.pk])

    def test_listar_y_consultar_viviendas(self):
        self.assertEqual(self.lista_url, '/api/viviendas/')
        respuesta = self.client.get(self.lista_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(len(respuesta.data['results']), 1)
        respuesta = self.client.get(self.detalle_url)
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(respuesta.data, {'id': self.vivienda.pk, **self.datos})

    def test_crear_vivienda(self):
        datos = {**self.datos, 'nombre': 'Casa nueva', 'numero': '13'}
        respuesta = self.client.post(self.lista_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        vivienda = Vivienda.objects.get(pk=respuesta.data['id'])
        self.assertEqual(vivienda.nombre, 'Casa nueva')
        self.assertEqual(vivienda.terreno, self.terreno)

    def test_actualizar_vivienda_completa(self):
        otro_terreno = Terreno.objects.create(
            nombre='Otro terreno', ubicacion='Rancagua',
            administrador=self.administrador,
        )
        datos = {
            'terreno': otro_terreno.pk, 'nombre': 'Departamento',
            'numero': '22B', 'tipo': 'Departamento', 'estado': False,
        }
        respuesta = self.client.put(self.detalle_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.vivienda.refresh_from_db()
        for campo, valor in datos.items():
            atributo = 'terreno_id' if campo == 'terreno' else campo
            self.assertEqual(getattr(self.vivienda, atributo), valor)

    def test_actualizar_vivienda_parcial(self):
        respuesta = self.client.patch(
            self.detalle_url, {'estado': False}, format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.vivienda.refresh_from_db()
        self.assertFalse(self.vivienda.estado)
        self.assertEqual(self.vivienda.nombre, self.datos['nombre'])

    def test_eliminar_vivienda(self):
        respuesta = self.client.delete(self.detalle_url)
        self.assertEqual(respuesta.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Vivienda.objects.filter(pk=self.vivienda.pk).exists())
        self.assertTrue(Terreno.objects.filter(pk=self.terreno.pk).exists())
        self.assertEqual(
            self.client.get(self.detalle_url).status_code,
            status.HTTP_404_NOT_FOUND,
        )

    def test_validar_campos_obligatorios_y_terreno(self):
        respuesta = self.client.post(self.lista_url, {}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ['terreno', 'nombre', 'numero', 'tipo']:
            self.assertIn(campo, respuesta.data)
        self.assertEqual(str(respuesta.data['nombre'][0]), 'Este campo es requerido.')
        datos = {**self.datos, 'terreno': self.terreno.pk + 1000}
        respuesta = self.client.post(self.lista_url, datos, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('terreno', respuesta.data)
        self.assertEqual(Vivienda.objects.count(), 1)

    def test_conservar_rutas_de_personas_y_terrenos(self):
        for nombre in ['persona-list', 'terreno-list']:
            respuesta = self.client.get(reverse(nombre))
            self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
            self.assertEqual(len(respuesta.data['results']), 1)
        self.assertEqual(str(self.administrador), 'Ana Perez')

    def asignar_persona(self, rol='CONVIVIENTE'):
        persona, _ = Persona.objects.get_or_create(
            username='residente',
            defaults={'email': 'residente@example.com', 'rut': '11111111-1'},
        )
        return self.client.post(
            reverse('vivienda-asignar-persona', args=[self.vivienda.pk]),
            {'persona': persona.pk, 'rol': rol}, format='json',
        )

    def test_superusuario_puede_asignar_sin_vinculo(self):
        self.credencial.delete()
        self.administrador.is_superuser = True
        respuesta = self.asignar_persona()
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        vinculo = PersonaVivienda.objects.get(pk=respuesta.data['id'])
        self.assertEqual(vinculo.vivienda, self.vivienda)
        self.assertEqual(vinculo.rol, 'CONVIVIENTE')
        self.assertTrue(vinculo.estado)
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_400_BAD_REQUEST)

    def test_propietario_administrador_asigna_en_su_vivienda(self):
        self.credencial.delete()
        self.retirar_administracion_terreno()
        PersonaVivienda.objects.create(
            persona=self.administrador, vivienda=self.vivienda,
            rol=PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR,
        )
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_201_CREATED)
        self.assertEqual(self.client.patch(self.detalle_url, {'nombre': 'Cambio indebido'}).status_code, 403)

    def test_staff_sin_autoridad_contextual_no_basta_para_asignar(self):
        self.credencial.delete()
        self.retirar_administracion_terreno()
        self.administrador.is_staff = True
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_403_FORBIDDEN)

    def test_vinculo_inactivo_no_permite_asignar(self):
        self.credencial.delete()
        self.retirar_administracion_terreno()
        PersonaVivienda.objects.create(
            persona=self.administrador, vivienda=self.vivienda,
            rol=PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR, estado=False,
        )
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_403_FORBIDDEN)

    def test_administrador_de_otra_vivienda_no_puede_asignar(self):
        self.credencial.delete()
        self.retirar_administracion_terreno()
        PersonaVivienda.objects.create(persona=self.administrador, vivienda=self.vivienda, rol='ARRENDATARIO')
        otra_vivienda = Vivienda.objects.create(
            terreno=self.terreno, nombre='Otra casa', numero='2', tipo='Casa',
        )
        PersonaVivienda.objects.create(
            persona=self.administrador, vivienda=otra_vivienda,
            rol=PersonaVivienda.Rol.PROPIETARIO_ADMINISTRADOR,
        )
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_403_FORBIDDEN)

    def test_api_permite_asignar_propietario_administrador_con_autoridad(self):
        self.administrador.is_superuser = True
        respuesta = self.asignar_persona('PROPIETARIO_ADMINISTRADOR')
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PersonaVivienda.objects.get().rol, 'PROPIETARIO_ADMINISTRADOR')

    def test_viviendas_requieren_autenticacion(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.get(self.lista_url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_401_UNAUTHORIZED)

    def test_administrador_global_asigna_en_cualquier_vivienda(self):
        otro_terreno = Terreno.objects.create(
            nombre='Otro terreno', ubicacion='Rancagua', administrador=self.administrador,
        )
        otra_vivienda = Vivienda.objects.create(
            terreno=otro_terreno, nombre='Otra vivienda', numero='3', tipo='Casa',
        )
        for vivienda in [self.vivienda, otra_vivienda]:
            respuesta = self.client.post(
                reverse('vivienda-asignar-persona', args=[vivienda.pk]),
                {'persona': self.administrador.pk, 'rol': 'PROPIETARIO'}, format='json',
            )
            self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)

    def test_asignacion_con_token_jwt(self):
        self.administrador.set_password('ClaveDePrueba-2026!')
        self.administrador.save()
        self.client.force_authenticate(user=None)
        respuesta = self.client.post(
            '/api/token/',
            {'username': self.administrador.username, 'password': 'ClaveDePrueba-2026!'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {respuesta.data['access']}")
        self.assertEqual(self.asignar_persona().status_code, status.HTTP_201_CREATED)

    def test_asignacion_rechaza_datos_incompletos_y_persona_inexistente(self):
        url = reverse('vivienda-asignar-persona', args=[self.vivienda.pk])
        respuesta = self.client.post(url, {}, format='json')
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('persona', respuesta.data)
        self.assertIn('rol', respuesta.data)
        respuesta = self.client.post(
            url, {'persona': self.administrador.pk + 1000, 'rol': 'PROPIETARIO'},
            format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('persona', respuesta.data)
        self.assertFalse(PersonaVivienda.objects.exists())

    def test_asignacion_rechaza_vivienda_inexistente(self):
        respuesta = self.client.post(
            reverse('vivienda-asignar-persona', args=[self.vivienda.pk + 1000]),
            {'persona': self.administrador.pk, 'rol': 'PROPIETARIO'}, format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(PersonaVivienda.objects.exists())

    def test_formulario_de_asignacion_muestra_persona_y_rol(self):
        respuesta = self.client.options(
            reverse('vivienda-asignar-persona', args=[self.vivienda.pk]),
        )
        self.assertEqual(respuesta.status_code, status.HTTP_200_OK)
        self.assertEqual(set(respuesta.data['actions']['POST']), {'persona', 'rol'})

    def test_vinculo_inactivo_permite_nueva_asignacion(self):
        PersonaVivienda.objects.create(
            persona=self.administrador, vivienda=self.vivienda,
            rol=PersonaVivienda.Rol.ARRENDATARIO, estado=False,
        )
        respuesta = self.client.post(
            reverse('vivienda-asignar-persona', args=[self.vivienda.pk]),
            {'persona': self.administrador.pk, 'rol': 'PROPIETARIO'}, format='json',
        )
        self.assertEqual(respuesta.status_code, status.HTTP_201_CREATED)
        self.assertEqual(PersonaVivienda.objects.filter(estado=True).count(), 1)
        self.assertEqual(PersonaVivienda.objects.filter(estado=False).count(), 1)

    def test_credencial_inactiva_o_de_otro_tipo_no_permite_gestionar(self):
        self.retirar_administracion_terreno()
        PersonaVivienda.objects.create(persona=self.administrador, vivienda=self.vivienda, rol='ARRENDATARIO')
        for tipo, estado in [('ADMINISTRADOR', False), ('RESIDENTE', True)]:
            with self.subTest(tipo=tipo, estado=estado):
                self.credencial.tipo = tipo
                self.credencial.estado = estado
                self.credencial.save()
                self.comprobar_gestion_denegada()

    def test_sin_credencial_solo_puede_consultar(self):
        self.credencial.delete()
        self.retirar_administracion_terreno()
        PersonaVivienda.objects.create(persona=self.administrador, vivienda=self.vivienda, rol='ARRENDATARIO')
        self.assertEqual(self.client.get(self.lista_url).status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(self.detalle_url).status_code, status.HTTP_200_OK)
        self.comprobar_gestion_denegada()

    def comprobar_gestion_denegada(self):
        respuestas = [
            self.client.post(self.lista_url, self.datos, format='json'),
            self.client.put(self.detalle_url, self.datos, format='json'),
            self.client.patch(self.detalle_url, {'estado': False}, format='json'),
            self.client.delete(self.detalle_url),
            self.asignar_persona(),
        ]
        for respuesta in respuestas:
            self.assertEqual(respuesta.status_code, status.HTTP_403_FORBIDDEN)
        self.vivienda.refresh_from_db()
        self.assertTrue(self.vivienda.estado)
        self.assertEqual(Vivienda.objects.count(), 1)
        self.assertEqual(PersonaVivienda.objects.count(), 1)

    def retirar_administracion_terreno(self):
        otro, _ = Persona.objects.get_or_create(username='otro_admin', defaults={'rut': 'otro', 'email': 'otro@example.com'})
        self.terreno.administrador = otro
        self.terreno.save()
