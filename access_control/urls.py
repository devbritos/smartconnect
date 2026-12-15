from rest_framework.routers import DefaultRouter
from django.urls import path
from logs.views import IntentoAccesoViewSet
from .invitations import InvitacionViewSet, CanjeInvitacionView
from .uid import AccesoUIDView

from .views import AutorizacionAccesoViewSet, PuntoAccesoViewSet, CredencialRFIDViewSet


router = DefaultRouter()
router.register(r'acceso', PuntoAccesoViewSet, basename='acceso')
router.register(r'autorizaciones', AutorizacionAccesoViewSet, basename='autorizacion')
router.register(r'invitaciones', InvitacionViewSet, basename='invitacion')
router.register(r'credenciales-rfid', CredencialRFIDViewSet, basename='credencial-rfid')

urlpatterns = [
    path('accesos/uid/', AccesoUIDView.as_view(), name='acceso-uid'),
    path('accesos/movil/', IntentoAccesoViewSet.as_view({'post': 'create'}), name='acceso-movil'),
    path('accesos/invitacion/', CanjeInvitacionView.as_view(), name='acceso-invitacion'),
] + router.urls
