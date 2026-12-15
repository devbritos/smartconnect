"""Pruebas aisladas en memoria, sin modificar la base PostgreSQL del proyecto."""

from .settings import *  # noqa: F403
ALLOWED_HOSTS = ['testserver', 'localhost', '127.0.0.1']


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    },
}
