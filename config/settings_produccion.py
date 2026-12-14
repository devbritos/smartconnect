"""EC2 detrás de Nginx que sobrescribe X-Forwarded-Proto."""
import os
os.environ['DJANGO_DEBUG'] = 'False'
from .settings import *  # noqa: E402,F403

DEBUG = False
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith(('django-insecure-', 'REEMPLAZAR', 'GENERAR_')):
    from django.core.exceptions import ImproperlyConfigured
    raise ImproperlyConfigured('Producción requiere DJANGO_SECRET_KEY aleatoria de al menos 50 caracteres.')
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
CACHES = {'default': {
    'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
    'LOCATION': 'smartc_cache',
}}
MAILERS = {'default': {'BACKEND': 'django.core.mail.backends.smtp.EmailBackend'}}
SECURE_HSTS_SECONDS = 3600
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
CSRF_TRUSTED_ORIGINS = os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS', '').split(',') if os.getenv('DJANGO_CSRF_TRUSTED_ORIGINS') else []
