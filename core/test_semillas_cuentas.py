from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from access_control.models import AutorizacionAcceso, PuntosAcceso, CredencialRFID
from logs.models import RegistroAcceso
from properties.models import PersonaVivienda, Terreno, TrabajadorTerreno, Vivienda
from users.models import Credencial, Persona


class CuentasSemillasTests(TestCase):
    def cargar(self):
        call_command('seed_demo', password='ClavePruebaSegura-2026!', stdout=StringIO())

    def foto(self):
        return {modelo._meta.label: list(modelo.objects.order_by('pk').values())
                for modelo in [Persona, Credencial, Terreno, Vivienda, PersonaVivienda,
                               TrabajadorTerreno, PuntosAcceso, AutorizacionAcceso, RegistroAcceso, CredencialRFID]}

    def test_repetir_conserva_cuentas_personalizadas_y_todas_sus_relaciones(self):
        self.cargar()
        for nombre in ['hec.residente', 'e.hidalgo']:
            usuario = Persona.objects.get(username=nombre)
            usuario.set_password('PersonalizadaParaPruebas-2026!')
            usuario.save()
        antes = self.foto()
        self.cargar()
        self.assertEqual(self.foto(), antes)
        self.assertFalse(Persona.objects.filter(username__in=['demo_residente', 'demo_trabajador']).exists())

    def test_actualiza_nombres_antiguos_sin_perder_identidad(self):
        self.cargar()
        ids = {}
        for actual, anterior in [('hec.residente', 'demo_residente'), ('e.hidalgo', 'demo_trabajador')]:
            usuario = Persona.objects.get(username=actual)
            ids[actual] = usuario.pk
            usuario.username = anterior
            usuario.save()
        self.cargar()
        for nombre, pk in ids.items():
            self.assertEqual(Persona.objects.get(username=nombre).pk, pk)
        self.assertEqual(Persona.objects.count(), 100)

    def test_conflicto_con_otra_persona_revierte_carga_completa(self):
        Persona.objects.create_user(username='e.hidalgo', email='otro@example.com', rut='otro-rut')
        antes = self.foto()
        with self.assertRaises(CommandError):
            self.cargar()
        self.assertEqual(self.foto(), antes)
