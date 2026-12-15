from rest_framework.pagination import PageNumberPagination
from rest_framework.filters import OrderingFilter


class Paginacion(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 100


class OrdenamientoEstable(OrderingFilter):
    """Solo campos permitidos por la vista; ID desempata cualquier orden."""
    def get_valid_fields(self, queryset, view, context=None):
        reales = {f.name for f in queryset.model._meta.fields}
        return [(campo, etiqueta) for campo, etiqueta in super().get_valid_fields(queryset, view, context)
                if campo in reales]

    def get_ordering(self, request, queryset, view):
        ordering = super().get_ordering(request, queryset, view) or ['id']
        if not any(c.lstrip('-') in ('id', 'pk') for c in ordering):
            ordering = [*ordering, 'id']
        return ordering
