from rest_framework.routers import DefaultRouter

from .views import AutorizacionAccesoViewSet, PuntoAccesoViewSet


router = DefaultRouter()
router.register(r'acceso', PuntoAccesoViewSet, basename='acceso')
router.register(r'autorizaciones', AutorizacionAccesoViewSet, basename='autorizacion')

urlpatterns = router.urls
