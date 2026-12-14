from django.contrib import admin

from django.contrib.auth.admin import UserAdmin

from .models import Credencial, Persona


@admin.register(Credencial)
class CredencialAdmin(admin.ModelAdmin):
    list_display = ['persona', 'tipo', 'estado']
    list_filter = ['tipo', 'estado']


@admin.register(Persona)
class PersonaAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Datos personales adicionales', {'fields': ('rut', 'telefono')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Datos personales adicionales', {'fields': ('email', 'rut', 'telefono')}),
    )
