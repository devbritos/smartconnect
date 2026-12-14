from django.contrib import admin

from .models import PersonaVivienda, Terreno, Vivienda


@admin.register(PersonaVivienda)
class PersonaViviendaAdmin(admin.ModelAdmin):
    list_display = ['persona', 'vivienda', 'rol', 'estado']
    list_filter = ['rol', 'estado']


admin.site.register(Terreno)
admin.site.register(Vivienda)
