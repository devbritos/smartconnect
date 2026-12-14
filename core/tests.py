from datetime import timedelta

from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import AccessToken

from access_control.models import PuntosAcceso
from properties.models import PersonaVivienda, Terreno, Vivienda
from users.models import Credencial, Persona


class IntegracionAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = Persona.objects.create_user(
            username='admin', password='ClaveAdminTemporal-2026!',
            email='admin@example.com', rut='10000000-1',
        )
        Credencial.objects.create(persona=cls.admin, tipo='ADMINISTRADOR')
        cls.residente = Persona.objects.create_user(
            username='residente', password='ClaveResidenteTemporal-2026!',
            email='residente@example.com', rut='20000000-2',
        )
        cls.ajeno = Persona.objects.create_user(
            username='ajeno', email='ajeno@example.com', rut='30000000-3',
        )
        cls.terreno = Terreno.objects.create(
            nombre='Terreno propio', ubicacion='Santiago', administrador=cls.admin,
        )
        cls.otro_terreno = Terreno.objects.create(
            nombre='Terreno ajeno', ubicacion='Rancagua', administrador=cls.ajeno,
        )
        cls.vivienda = Vivienda.objects.create(
            terreno=cls.terreno, nombre='Casa propia', numero='1', tipo='Casa',
        )
        cls.otra_vivienda = Vivienda.objects.create(
            terreno=cls.otro_terreno, nombre='Casa ajena', numero='2', tipo='Casa',
        )
        cls.vecina = Vivienda.objects.create(
            terreno=cls.terreno, nombre='Casa vecina', numero='3', tipo='Casa',
        )
        cls.vinculo = PersonaVivienda.objects.create(
            persona=cls.residente, vivienda=cls.vivienda, rol='ARRENDATARIO',
        )
        cls.acceso = PuntosAcceso.objects.create(
            terreno=cls.terreno, nombre='Acceso propio', tipo='Puerta',
        )
        cls.otro_acceso = PuntosAcceso.objects.create(
            terreno=cls.otro_terreno, nombre='Acceso ajeno', tipo='Porton',
        )

    def setUp(self):
        self.recursos = [
            ('persona', Persona, self.residente.pk, {
                'username': 'nueva', 'email': 'nueva@example.com', 'rut': '40000000-4',
                'first_name': 'Ana', 'last_name': 'Perez', 'telefono': '123456789',
            }, 'first_name'),
            ('terreno', Terreno, self.terreno.pk, {
                'nombre': 'Terreno nuevo', 'ubicacion': 'Talca', 'administrador': self.admin.pk,
            }, 'nombre'),
            ('vivienda', Vivienda, self.vivienda.pk, {
                'terreno': self.terreno.pk, 'nombre': 'Vivienda nueva',
                'numero': '10', 'tipo': 'Casa', 'estado': True,
            }, 'nombre'),
            ('acceso', PuntosAcceso, self.acceso.pk, {
                'terreno': self.terreno.pk, 'nombre': 'Acceso nuevo', 'tipo': 'Puerta', 'estado': True,
            }, 'nombre'),
        ]

    def foto_bd(self):
        return {
            modelo._meta.label: list(modelo.objects.order_by('pk').values())
            for modelo in [Persona, Credencial, Terreno, Vivienda, PuntosAcceso, PersonaVivienda]
        }

    def test_crud_completo_de_los_cuatro_maestros_persiste(self):
        self.client.force_authenticate(self.admin)
        for nombre, modelo, _, datos, campo in self.recursos:
            with self.subTest(recurso=nombre):
                lista = reverse(f'{nombre}-list')
                respuesta = self.client.post(lista, datos, format='json')
                self.assertEqual(respuesta.status_code, 201, respuesta.data)
                pk = respuesta.data['id']
                detalle = reverse(f'{nombre}-detail', args=[pk])
                self.assertTrue(modelo.objects.filter(pk=pk).exists())
                self.assertEqual(self.client.get(detalle).status_code, 200)
                self.assertIn(pk, [fila['id'] for fila in self.client.get(lista).data['results']])
                actualizados = {**datos, campo: 'Cambio completo'}
                self.assertEqual(self.client.put(detalle, actualizados, format='json').status_code, 200)
                self.assertEqual(getattr(modelo.objects.get(pk=pk), campo), 'Cambio completo')
                self.assertEqual(self.client.patch(detalle, {campo: 'Cambio parcial'}, format='json').status_code, 200)
                self.assertEqual(getattr(modelo.objects.get(pk=pk), campo), 'Cambio parcial')
                self.assertEqual(self.client.delete(detalle).status_code, 204)
                self.assertFalse(modelo.objects.filter(pk=pk).exists())
                self.assertEqual(self.client.get(detalle).status_code, 404)

    def test_sin_token_cada_metodo_devuelve_401_y_conserva_bd(self):
        self.comprobar_rechazos(401, incluir_consultas=True)

    def test_usuario_comun_recibe_403_al_modificar_cualquier_maestro(self):
        self.client.force_authenticate(self.residente)
        self.comprobar_rechazos(403)

    def test_credencial_sin_vinculo_no_permite_modificar(self):
        # El rol contextual del administrador del terreno tiene autoridad propia.
        # Una credencial aislada de una persona sin terrenos no la otorga.
        self.client.force_authenticate(self.residente)
        credencial = Credencial.objects.create(persona=self.residente, tipo='ADMINISTRADOR')
        for tipo, estado in [('ADMINISTRADOR', False), ('RESIDENTE', True)]:
            with self.subTest(tipo=tipo, estado=estado):
                credencial.tipo = tipo
                credencial.estado = estado
                credencial.save()
                self.comprobar_rechazos(403)

    def comprobar_rechazos(self, codigo, incluir_consultas=False):
        antes = self.foto_bd()
        for nombre, _, pk, datos, campo in self.recursos:
            with self.subTest(recurso=nombre):
                lista = reverse(f'{nombre}-list')
                detalle = reverse(f'{nombre}-detail', args=[pk])
                respuestas = [
                    self.client.post(lista, datos, format='json'),
                    self.client.put(detalle, datos, format='json'),
                    self.client.patch(detalle, {campo: 'Cambio prohibido'}, format='json'),
                    self.client.delete(detalle),
                ]
                if incluir_consultas:
                    respuestas += [self.client.get(lista), self.client.get(detalle)]
                for respuesta in respuestas:
                    self.assertEqual(respuesta.status_code, codigo)
                self.assertEqual(self.foto_bd(), antes)

    def test_eliminacion_protegida_devuelve_409_sin_cambiar_bd(self):
        self.client.force_authenticate(self.admin)
        antes = self.foto_bd()
        respuesta = self.client.delete(reverse('persona-detail', args=[self.admin.pk]))
        self.assertEqual(respuesta.status_code, 409)
        self.assertIn('detail', respuesta.data)
        self.assertEqual(self.foto_bd(), antes)

    def test_residente_solo_consulta_sus_datos_y_su_alcance(self):
        self.client.force_authenticate(self.residente)
        esperados = {
            'persona': [self.residente.pk], 'terreno': [self.terreno.pk],
            'vivienda': [self.vivienda.pk], 'acceso': [self.acceso.pk],
        }
        for nombre, ids in esperados.items():
            respuesta = self.client.get(reverse(f'{nombre}-list'))
            self.assertEqual(respuesta.status_code, 200)
            self.assertEqual([fila['id'] for fila in respuesta.data['results']], ids)
        for nombre, pk in [
            ('persona', self.ajeno.pk), ('terreno', self.otro_terreno.pk),
            ('vivienda', self.otra_vivienda.pk), ('vivienda', self.vecina.pk),
            ('acceso', self.otro_acceso.pk),
        ]:
            self.assertEqual(self.client.get(reverse(f'{nombre}-detail', args=[pk])).status_code, 404)

    def test_vinculo_inactivo_no_da_acceso_y_no_duplica_listados(self):
        self.client.force_authenticate(self.residente)
        PersonaVivienda.objects.create(
            persona=self.residente, vivienda=self.vecina, rol='CONVIVIENTE',
        )
        for nombre in ['terreno', 'acceso']:
            self.assertEqual(len(self.client.get(reverse(f'{nombre}-list')).data['results']), 1)
        PersonaVivienda.objects.filter(persona=self.residente).update(estado=False)
        for nombre in ['terreno', 'vivienda', 'acceso']:
            self.assertEqual(self.client.get(reverse(f'{nombre}-list')).data['results'], [])

    def test_admin_consulta_su_ambito_y_superusuario_maestros_globales(self):
        superusuario = Persona.objects.create_superuser(
            username='super', email='super@example.com', rut='50000000-5',
            password='ClaveSuperTemporal-2026!',
        )
        for usuario in [self.admin, superusuario]:
            self.client.force_authenticate(usuario)
            for nombre, modelo, _, _, _ in self.recursos:
                respuesta = self.client.get(reverse(f'{nombre}-list'))
                self.assertEqual(respuesta.status_code, 200)
                if usuario.is_superuser:
                    self.assertEqual(respuesta.data['count'], modelo.objects.count())
                else:
                    esperados = {'persona': 2, 'terreno': 1, 'vivienda': 2, 'acceso': 1}
                    self.assertEqual(respuesta.data['count'], esperados[nombre])

    def test_crear_cuenta_y_renovar_token_para_usarlo(self):
        self.client.force_authenticate(self.admin)
        datos = {**self.recursos[0][3], 'password': 'ClaveNuevaTemporal-2026!'}
        respuesta = self.client.post(reverse('persona-list'), datos, format='json')
        self.assertEqual(respuesta.status_code, 201)
        self.assertNotIn('password', respuesta.data)
        persona = Persona.objects.get(pk=respuesta.data['id'])
        self.assertTrue(persona.check_password(datos['password']))
        self.client.force_authenticate(user=None)
        token = self.client.post('/api/token/', {
            'username': datos['username'], 'password': datos['password'],
        }, format='json')
        self.assertEqual(token.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")
        self.assertEqual(self.client.get(reverse('persona-detail', args=[persona.pk])).status_code, 200)
        renovacion = self.client.post('/api/token/refresh/', {'refresh': token.data['refresh']}, format='json')
        self.assertEqual(renovacion.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {renovacion.data['access']}")
        self.assertEqual(self.client.get(reverse('persona-detail', args=[persona.pk])).status_code, 200)
        self.assertEqual(self.client.post(reverse('vivienda-list'), self.recursos[2][3], format='json').status_code, 403)

    def test_tokens_invalidos_y_vencidos_devuelven_401(self):
        vencido = AccessToken.for_user(self.admin)
        vencido.set_exp(lifetime=timedelta(seconds=-1))
        for token in ['token-invalido', str(vencido)]:
            self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
            for nombre, _, _, _, _ in self.recursos:
                self.assertEqual(self.client.get(reverse(f'{nombre}-list')).status_code, 401)
        for datos in [{'refresh': 'invalido'}, {'refresh': str(AccessToken.for_user(self.admin))}]:
            self.assertEqual(self.client.post('/api/token/refresh/', datos, format='json').status_code, 401)

    def test_cambio_de_password_se_cifra_y_contrasena_debil_no_cambia_bd(self):
        self.client.force_authenticate(self.admin)
        url = reverse('persona-detail', args=[self.residente.pk])
        antes = self.foto_bd()
        respuesta = self.client.patch(url, {'password': '123'}, format='json')
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(self.foto_bd(), antes)
        respuesta = self.client.patch(url, {'password': 'OtraClaveTemporal-2026!'}, format='json')
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn('password', respuesta.data)
        self.residente.refresh_from_db()
        self.assertTrue(self.residente.check_password('OtraClaveTemporal-2026!'))

    def test_rechazos_de_negocio_conservan_toda_la_bd(self):
        self.client.force_authenticate(self.admin)
        url = reverse('vivienda-asignar-persona', args=[self.vivienda.pk])
        casos = [
            {'persona': self.residente.pk, 'rol': 'ARRENDATARIO'},
            {'persona': self.ajeno.pk, 'rol': 'ADMINISTRADOR'},
            {'persona': 999999, 'rol': 'CONVIVIENTE'},
            {},
        ]
        for datos in casos:
            antes = self.foto_bd()
            self.assertEqual(self.client.post(url, datos, format='json').status_code, 400)
            self.assertEqual(self.foto_bd(), antes)
        for objeto, atributo in [
            (self.vivienda, 'estado'), (self.terreno, 'estado'), (self.ajeno, 'is_active'),
        ]:
            setattr(objeto, atributo, False)
            objeto.save()
            antes = self.foto_bd()
            respuesta = self.client.post(url, {'persona': self.ajeno.pk, 'rol': 'CONVIVIENTE'}, format='json')
            self.assertEqual(respuesta.status_code, 400)
            self.assertEqual(self.foto_bd(), antes)
            setattr(objeto, atributo, True)
            objeto.save()
