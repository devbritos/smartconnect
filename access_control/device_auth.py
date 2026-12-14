from django.contrib.auth.hashers import check_password
from rest_framework.authentication import BaseAuthentication, get_authorization_header
from rest_framework.exceptions import AuthenticationFailed
from .models import DispositivoLector


class AutenticacionLector(BaseAuthentication):
    """Authorization: Device <id>:<clave>; nunca acepta JWT de residentes."""
    def authenticate(self, request):
        header = get_authorization_header(request).split()
        if not header:
            return None
        try:
            if len(header) != 2 or header[0].lower() != b'device':
                raise ValueError
            identificador, clave = header[1].decode('ascii').split(':', 1)
            lector = DispositivoLector.objects.select_related('acceso__terreno').get(pk=int(identificador), estado=True)
            if not check_password(clave, lector.clave_hash):
                raise ValueError
        except (ValueError, UnicodeError, DispositivoLector.DoesNotExist):
            raise AuthenticationFailed('Credencial de lector inválida.')
        # El lector no representa a una persona: request.auth contiene el dispositivo.
        return (None, lector)

    def authenticate_header(self, request):
        return 'Device'
