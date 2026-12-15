import secrets
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from access_control.models import DispositivoLector, PuntosAcceso


class Command(BaseCommand):
    help = 'Crea un lector vinculado a una puerta; la clave se guarda cifrada como hash.'

    def add_arguments(self, parser):
        parser.add_argument('--acceso', required=True, type=int)
        parser.add_argument('--nombre', required=True)

    def handle(self, *args, **options):
        if len(options['nombre'].strip()) < 3:
            raise CommandError('El nombre requiere al menos tres caracteres.')
        try:
            acceso = PuntosAcceso.objects.get(pk=options['acceso'])
        except PuntosAcceso.DoesNotExist:
            raise CommandError('Acceso inexistente.')
        clave = secrets.token_urlsafe(32)
        lector = DispositivoLector.objects.create(nombre=options['nombre'], acceso=acceso, clave_hash=make_password(clave))
        self.stdout.write(f'Guardar una sola vez en el lector/Apidog: Authorization: Device {lector.pk}:{clave}')
