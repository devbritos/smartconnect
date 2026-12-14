# Despliegue EC2 — pendiente de verificar en la instancia

Estas son plantillas revisables. No se han ejecutado en AWS. Se confirmó
**Amazon Linux**, **MariaDB** y la IP **52.0.242.66**; faltan versiones de SO/BD,
dominio HTTPS y disposición actual del servicio.
No reemplazar una instalación existente sin adaptar sus rutas y usuario.

Primero, en EC2, obtener datos de diagnóstico sin mostrar secretos:

```bash
cat /etc/os-release
python3 --version
command -v psql mysql nginx gunicorn
systemctl list-units --type=service --state=running
```

No compartir el contenido de `.env`, claves privadas ni el resultado de
`systemctl show` si contiene variables secretas. Amazon Linux 2023 usa dnf;
Amazon Linux 2 usa yum. Confirmar versión y paquetes existentes antes de
elegir comandos de instalación, y usar un Python compatible con requirements.txt.

## Configuración

Arquitectura propuesta sobre el servicio detectado: cliente HTTPS → Apache (443, TLS)
→ Gunicorn en 127.0.0.1:8000 → Django → PostgreSQL o MySQL.
Usar `config.settings_produccion`, que fuerza DEBUG=False, cookies seguras,
redirección HTTPS y lectura de secretos externos. No exponer el puerto 8000.
El proxy sobrescribe X-Forwarded-Proto y X-Forwarded-For. Si hay ALB/CloudFront,
hay que adaptar la confianza en proxies antes de aplicar esta plantilla.

En Security Groups: 443 público, 80 para redirección/validación TLS y 22 solo
desde la IP administrativa. La BD debe aceptar tráfico únicamente desde la
aplicación; no publicar 3306/5432. Los servicios existentes se verifican primero.

Guardar `.env` fuera de Git, con permisos de lectura solo para el usuario del
servicio (por ejemplo `/opt/smartconnect/.env`, `chmod 600 .env`). Configurar:

```dotenv
DJANGO_DEBUG=False
DJANGO_SECRET_KEY=GENERAR_UN_SECRETO_ALEATORIO_DE_AL_MENOS_50_CARACTERES
DJANGO_ALLOWED_HOSTS=api.ejemplo.cl
DJANGO_CSRF_TRUSTED_ORIGINS=https://api.ejemplo.cl
PROJECT_AUTHORS=Nombre Apellido,Nombre Otro
DB_ENGINE=django.db.backends.mysql
DB_NAME=smartc
DB_USER=usuario_del_servicio
DB_PASSWORD=CONFIGURAR_SOLO_EN_EC2
DB_HOST=host_privado_de_la_bd
DB_PORT=3306
```

Para la MariaDB confirmada: `DB_ENGINE=django.db.backends.mysql`, puerto 3306 e
instalar `requirements-mysql.txt`. Django 6.1 requiere MariaDB 10.11 o superior
(MySQL 8.4 o superior si ese fuese el servidor real), con InnoDB. Confirmar con
`mariadb --version` y `SELECT VERSION();` ejecutado en el cliente de BD.
PostgreSQL usa `requirements.txt` y requiere `DB_ENGINE=django.db.backends.postgresql`.
Sin DB_ENGINE se conserva el MySQL del código original; no se cambia de motor
automáticamente. Los paquetes del sistema para Python y los
drivers dependen de Ubuntu/Amazon Linux; confirmar la distribución antes de instalarlos.

La clave que anteriormente estaba en settings.py debe considerarse publicada:
usar una clave nueva en EC2. Cambiarla invalida los JWT previos; volver a iniciar sesión.

## Aplicación de una actualización

1. Respaldar la BD y registrar el commit actualmente desplegado.
2. Llevar la rama revisada a EC2 conservando el `.env` existente y adaptándolo.
3. Instalar dependencias dentro del entorno virtual.
4. Revisar el plan y aplicar migraciones. No cambies de motor para ejecutar esta actualización.

```bash
.venv/bin/python manage.py migrate --plan --settings=config.settings_produccion
.venv/bin/python manage.py migrate --settings=config.settings_produccion
.venv/bin/python manage.py createcachetable --settings=config.settings_produccion
.venv/bin/python manage.py collectstatic --noinput --settings=config.settings_produccion
.venv/bin/python manage.py check --deploy --settings=config.settings_produccion
```

La comprobación local de producción conserva dos advertencias de HSTS:
subdominios y preload están deshabilitados hasta confirmar el dominio y su
propiedad. Esto es deliberado; no declarar seguros otros subdominios sin revisarlos.
El backend SMTP está configurado, pero no se exige envío de correo ni recuperación
de contraseña en esta pauta; si se incorpora, configurar su servicio antes de usarlo.

5. Cargar semillas dos veces solo en la BD de demostración. No crean ni restablecen
contraseñas de cuentas existentes. Usar una contraseña privada en AWS mediante
`SMARTC_DEMO_PASSWORD`; no publicar la contraseña local de demostración.
6. Crear el lector simulado del acceso permitido:

```bash
.venv/bin/python manage.py crear_lector --acceso ID --nombre 'Lector porton'
```

El comando imprime la clave una sola vez, almacena solo su hash. Guardarla en
una variable privada de Apidog; no incluirla en capturas o exportaciones.
Para desactivar el lector usar Django shell y cambiar `estado=False`.

7. Adaptar `deploy/smartconnect.service`: usuario existente y directorio real.
Gunicorn solo escucha en loopback. Instalar/recargar el servicio con systemd.
8. Adaptar `deploy/apache-smartconnect.conf.example` al dominio con certificado válido.
Obtener el certificado antes de activar el bloque HTTPS; validar con `httpd -t`
y recargar Apache.
Revisar primero `httpd -S` y `httpd -M`, para respetar VirtualHosts y módulos
existentes. No se ha solicitado ni emitido un certificado desde este equipo.
La plantilla Nginx queda como alternativa si se decide cambiar de proxy;
no habilitar ambos sobre los mismos puertos. Confirmar política de SELinux
si Apache no logra conectar al Gunicorn de loopback.
9. Reiniciar el servicio y verificar HTTPS desde otro equipo.

## Evidencias pendientes

- IP confirmada: **52.0.242.66**. URL HTTPS funcional: **pendiente**.
- `/api/info/` remoto con todos los integrantes; login y renovación JWT.
- Seis pruebas: UID permitido/bloqueado, móvil permitido/sin autorización,
  QR primer canje permitido/segundo denegado. En cada una mostrar intento persistido.
- QR vencido, revocado, puerta incorrecta, cambio de duración y permisos.
- Dos páginas y orden ascendente/descendente; 400/401/403/404 JSON con DEBUG=False.
- Capturas sin secretos, informe PDF definitivo y hash del commit revisado.

## Prueba real de concurrencia

SQLite no verifica bloqueos de filas. En un entorno separado con MySQL/PostgreSQL,
el usuario de pruebas necesita crear `test_<DB_NAME>`. No usar la BD de producción
como BD de tests ni habilitar opciones para reutilizarla.

```bash
.venv/bin/python manage.py test access_control.test_eva4.CanjeConcurrenteTests --settings=config.settings_pruebas_integracion --noinput
```

La prueba dispara dos hilos/conexiones y exige un solo permiso y dos intentos
persistidos. Su ejecución contra la BD real sigue pendiente.

Referencias consultadas: [checklist Django](https://docs.djangoproject.com/en/6.0/howto/deployment/checklist/),
[bloqueos de filas](https://docs.djangoproject.com/en/6.0/ref/models/querysets/#select-for-update),
[limitación de solicitudes DRF](https://www.django-rest-framework.org/api-guide/throttling/),
[paquetes Amazon Linux 2023](https://docs.aws.amazon.com/linux/al2023/ug/package-management.html),
[compatibilidad MariaDB/MySQL en Django 6.1](https://docs.djangoproject.com/en/6.1/ref/databases/#mariadb-notes).
En producción DRF usa una cache compartida en BD (`smartc_cache`), que se crea
con `createcachetable`. Así los workers de Gunicorn comparten los contadores.
El límite es 20/minuto por IP y, como documenta DRF, es aproximado bajo concurrencia.
La alternativa Nginx añade un límite en el proxy. Los límites no sustituyen controles de red.

## Comprobación pública del 14 de diciembre de 2026

- `http://52.0.242.66/api/info/`: 404 HTML emitido por Apache de Amazon Linux.
- `https://52.0.242.66/api/info/`: timeout de conexión (5 segundos).
- `http://52.0.242.66:8000/api/info/`: timeout de conexión (5 segundos).

Esto confirma un servidor HTTP accesible, pero no una API Django accesible en
estas rutas. No prueba que Django esté detenido: podría usar otra ruta/puerto,
un VirtualHost por dominio o estar limitado por firewall/Security Groups.
Pendiente inspeccionar la configuración del host. No se modificó EC2.
