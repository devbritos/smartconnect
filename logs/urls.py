from rest_framework.routers import DefaultRouter

from .views import HistorialViewSet, IntentoAccesoViewSet

router = DefaultRouter()
router.register('historial', HistorialViewSet, basename='historial')
router.register('intentos-acceso', IntentoAccesoViewSet, basename='intento-acceso')
urlpatterns = router.urls
