from rest_framework.routers import DefaultRouter
from django.urls import path
from logs.views import IntentoAccesoViewSet

from .views import AutorizacionAccesoViewSet, PuntoAccesoViewSet


router = DefaultRouter()
router.register(r'acceso', PuntoAccesoViewSet, basename='acceso')
router.register(r'autorizaciones', AutorizacionAccesoViewSet, basename='autorizacion')

urlpatterns = [path('accesos/movil/', IntentoAccesoViewSet.as_view({'post': 'create'}), name='acceso-movil')] + router.urls
