from core.permissions import es_administrador
from core.viewsets import MaestroViewSet
from .models import Persona
from .serializers import PersonaSerializer


class PersonaViewSet(MaestroViewSet):
    """Administración de personas y consulta del perfil propio."""
    queryset = Persona.objects.all()
    serializer_class = PersonaSerializer
    def get_queryset(self):
        personas = super().get_queryset()
        usuario = self.request.user
        if es_administrador(usuario) or usuario.terrenos_administrados.exists():
            return personas
        if not usuario.is_authenticated:
            return personas.none()
        return personas.filter(pk=usuario.pk)


