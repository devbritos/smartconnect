"""Exporta las tablas/columnas reales declaradas por Django sin abrir la BD.
Ejecutar desde la raíz: .venv/Scripts/python scripts/exportar_modelo_fisico.py
"""
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_pruebas')
import django
django.setup()
from django.apps import apps


def generar():
    lineas = [
        '# Modelo físico declarado por Django', '',
        'Diccionario generado desde `_meta`, con nombres reales de tablas y columnas.',
        'Incluye claves, nulabilidad, longitudes, índices y restricciones. Las migraciones',
        'son la fuente ejecutable del esquema. EC2 usa MariaDB mediante el backend MySQL;',
        'los tipos mostrados son los campos Django, cuya traducción SQL depende del motor.',
        'No representa una inspección de la base de producción ni confirma sus migraciones.', '',
        'Regenerar con `python scripts/exportar_modelo_fisico.py`.', '',
    ]
    for app in ['users', 'properties', 'access_control', 'logs']:
        for modelo in apps.get_app_config(app).get_models():
            lineas += [f'## `{modelo._meta.db_table}`', '',
                       '| Columna | Tipo declarado | NULL | Claves / índice / referencia |',
                       '|---|---|---|---|']
            for campo in modelo._meta.local_fields:
                tipo = campo.get_internal_type()
                if campo.max_length:
                    tipo += f'({campo.max_length})'
                claves = []
                if campo.primary_key:
                    claves.append('PK')
                elif campo.unique:
                    claves.append('UNIQUE')
                elif campo.db_index:
                    claves.append('INDEX')
                if campo.is_relation:
                    destino = campo.target_field
                    claves.append(f'FK → {destino.model._meta.db_table}.{destino.column}; {campo.remote_field.on_delete.__name__}')
                if campo.generated:
                    claves.append('GENERATED STORED: CASE WHEN estado THEN 1 ELSE NULL END')
                lineas.append(f'| {campo.column} | {tipo} | {"Sí" if campo.null else "No"} | {"; ".join(claves) or "—"} |')
            lineas.append('')
            for restriccion in modelo._meta.constraints:
                lineas.append(f'- `{restriccion.name}`: `{str(restriccion).replace("|", "/")}`')
            for campo in modelo._meta.local_many_to_many:
                tabla = campo.remote_field.through._meta.db_table
                lineas.append(f'- Relación M:N `{campo.name}` mediante `{tabla}`, administrada por Django.')
            lineas += ['', f'Orden de modelo: `{modelo._meta.ordering or "según vista API (id por defecto)"}`.', '']
    lineas += [
        '## Restricciones y estados del negocio', '',
        '- Persona: username, RUT y email únicos; claves de cuenta almacenadas como hash.',
        '- PersonaVivienda: UNIQUE(persona_id, vivienda_id, vinculo_activo). El valor generado NULL permite vínculos históricos inactivos.',
        '- Autorizaciones y trabajos: CHECK fecha_fin > fecha_inicio.',
        '- Terreno e invitación: CHECK duración entre 1 y 1440 minutos.',
        '- RFID: UID único. Lector: FK a una sola puerta y clave hash; no se utiliza MAC.',
        '- QR: código único aleatorio; emisión, vencimiento, utilización y revocación en columnas separadas.',
        '- El estado de invitación se calcula; no existe columna estado editable.',
        '- RegistroAcceso: fecha y hora del servidor, persona nullable para QR/UID desconocido; no almacena token ni código.',
        '- PROTECT conserva trazabilidad de intentos, invitaciones y auditoría.',
        '- Las tablas de auth, sesiones y administración se crean con las migraciones de Django.', '',
    ]
    destino = BASE_DIR / 'docs' / 'MODELO_FISICO.md'
    destino.write_text('\n'.join(lineas), encoding='utf-8')
    print(f'Modelo físico generado: {destino.name}')


if __name__ == '__main__':
    generar()
