from django.conf import settings
from django.http import JsonResponse
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@api_view(['GET'])
@authentication_classes([])
@permission_classes([AllowAny])
def info(request):
    return Response({
        'autor': settings.PROJECT_AUTHORS,
        'asignatura': 'Programación Back End', 'proyecto': 'SmartConnect',
        'descripcion': 'Control simulado de ingresos por móvil, RFID e invitaciones QR.',
        'version': '1.0',
    })


def error404(request, exception):
    return JsonResponse({'detail': 'Recurso o ruta inexistente.'}, status=404)


def error500(request):
    return JsonResponse({'detail': 'Error interno del servidor.'}, status=500)
