#
from rest_framework.routers import DefaultRouter
from .views import TerrenoViewSet, ViviendaViewSet


router = DefaultRouter()

#The router automatically generates the URLs for your CRUD.
router.register(
    r'terrenos',
    TerrenoViewSet,
    basename = 'terreno'
)

router.register(r'viviendas', ViviendaViewSet, basename='vivienda')

urlpatterns = router.urls



