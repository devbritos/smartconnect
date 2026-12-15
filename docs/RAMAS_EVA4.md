# Ramas, comandos y hashes de EVA4

Correcciones autorizadas completadas con commits nuevos y merges. Se conservaron todos los commits originales. Estas correcciones no se publicaron desde esta sesion.

Las ocho ramas son encadenadas. Cada PR debe apuntar a la rama anterior como base, empezando por develop. Integrar en el orden de la tabla.

## Hashes del codigo verificado

Los hashes completos de esta tabla identifican el codigo probado antes del commit que agrega esta guia. El hash actual de la rama de documentacion incluye ademas esta guia: obtenerlo con git rev-parse feature/documentacion-eva4.

| Rama | Base del PR | Hash completo verificado | Pruebas correctas |
|---|---|---|---|
| feature/info-proyecto | develop | `c236fab694610379f8c31e0d026496a38e39b0d6` | 63 |
| feature/permisos-contextuales | feature/info-proyecto | `bf1d6d48f563b617f86815b855865c734510b78e` | 63 |
| feature/paginacion-ordenamiento | feature/permisos-contextuales | `17f54f4c83941052c030fe8c0ed7e14c1c3ad157` | 63 |
| feature/historial-multimedio | feature/paginacion-ordenamiento | `3c8e34521d4ce1d617b3ee3fa6d43b9d32853725` | 63 |
| feature/invitaciones-qr | feature/historial-multimedio | `fce73437bc999aa7d5abfbd2a8fec475576319bf` | 79 |
| feature/acceso-uid | feature/invitaciones-qr | `2ec9a884304bb8b81624dc51f393a08166942cb2` | 82 |
| feature/despliegue-ec2 | feature/acceso-uid | `66638161fbf9aeed67f09b185fda5ec23e25f600` | 82 |
| feature/documentacion-eva4 | feature/despliegue-ec2 | `2e5a7f4f1af4deeb99f2be760717e2ef6960f898` | 82 |

Las ramas QR, UID, despliegue y documentacion omiten una prueba de concurrencia que necesita MariaDB/PostgreSQL. Las otras cuatro ejecutan 63 pruebas sin omisiones. Todas pasan makemigrations --check --dry-run usando settings_pruebas. Info y permisos conservan advertencias de ordenamiento de la base original; se resuelven en la rama de paginacion.

## Comandos originales de cada funcionalidad

Los commits ya existen: no repetir los comandos. Los archivos compartidos tenian contenido distinto en cada etapa; git add sobre la version final no reconstruye por si solo esos commits.

### 1. feature/info-proyecto

Commit original: `9c4678ed1ff44e58f0d6b90658f1338b3247c45c`.

```bash
git switch feature/info-proyecto
git add config/settings.py
git add config/urls.py
git add core/views.py
git commit -m "Agrega consulta publica de informacion y autores"
```

### 2. feature/permisos-contextuales

Commit original: `3838990d6441bcc24a41e9fd98464f9b129001e5`.

```bash
git switch feature/permisos-contextuales
git add access_control/serializers.py
git add access_control/views.py
git add core/permissions.py
git add core/tests.py
git add core/viewsets.py
git add properties/migrations/0005_vinculo_activo_unico.py
git add properties/serializers.py
git add properties/tests.py
git add properties/views.py
git add users/migrations/0003_persona_creada_por.py
git add users/models.py
git add users/serializers.py
git add users/views.py
git commit -m "Restringe gestion por terreno y vivienda y valida asignaciones"
```

### 3. feature/paginacion-ordenamiento

Commit original: `b9a3fb8b9f45dc9a0abf143a95e3062afa7016d2`.

```bash
git switch feature/paginacion-ordenamiento
git add access_control/tests.py
git add config/settings.py
git add core/pagination.py
git add core/tests.py
git add core/viewsets.py
git add logs/test_operacion.py
git add properties/tests.py
git commit -m "Pagina colecciones y agrega ordenamiento con desempate estable"
```

### 4. feature/historial-multimedio

Commit original: `c4bfc6e4fed7a30aecb66be887b21a59f65776a8`.

```bash
git switch feature/historial-multimedio
git add access_control/urls.py
git add logs/migrations/0002_medio_identidad_opcional.py
git add logs/models.py
git add logs/serializers.py
git add logs/views.py
git commit -m "Amplia historial con medio e identidades opcionales y conserva acceso movil"
```

### 5. feature/invitaciones-qr

Commit original: `407baf8e888692272bd1a96127b2961d19bbe73c`.

```bash
git switch feature/invitaciones-qr
git add access_control/domain_permissions.py
git add access_control/invitations.py
git add access_control/migrations/0003_invitaciones.py
git add access_control/models.py
git add access_control/services.py
git add access_control/test_eva4.py
git add access_control/urls.py
git add config/settings.py
git add config/settings_pruebas_integracion.py
git add logs/migrations/0003_invitados_qr.py
git add logs/models.py
git add logs/serializers.py
git add logs/views.py
git add properties/migrations/0006_duracion_invitaciones.py
git add properties/models.py
git add properties/serializers.py
git add properties/views.py
git add requirements.txt
git commit -m "Implementa invitaciones QR de uso unico con duracion y auditoria"
```

### 6. feature/acceso-uid

Commit original: `7b966a5be03478049f1c1b9ffccb68e33b159505`.

```bash
git switch feature/acceso-uid
git add access_control/device_auth.py
git add access_control/management/__init__.py
git add access_control/management/commands/__init__.py
git add access_control/management/commands/crear_lector.py
git add access_control/migrations/0004_credenciales_lectores.py
git add access_control/models.py
git add access_control/test_eva4.py
git add access_control/uid.py
git add access_control/urls.py
git add access_control/views.py
git add core/management/commands/seed_demo.py
git add core/test_semillas_cuentas.py
git commit -m "Agrega tarjetas RFID y autenticacion de lectores por puerta"
```

### 7. feature/despliegue-ec2

Commit original: `7f9290643b913cec007e207191e1eba471a914ab`.

```bash
git switch feature/despliegue-ec2
git add .env.example
git add .gitignore
git add config/settings.py
git add config/settings_produccion.py
git add config/settings_pruebas.py
git add deploy/apache-smartconnect.conf.example
git add deploy/nginx.conf.example
git add deploy/smartconnect.service
git add requirements-mysql.txt
git add requirements.txt
git commit -m "Prepara configuracion segura y servicios para EC2"
```

### 8. feature/documentacion-eva4

Commit original: `8e1e7f9c58a63bf32a3b991770fbddac39cd0a72`.

```bash
git switch feature/documentacion-eva4
git add README.md
git add docs/EC2.md
git add docs/ER.md
git add docs/EVA4.md
git add docs/MODELO_FISICO.md
git add docs/SmartConnect.postman_collection.json
git add scripts/exportar_modelo_fisico.py
git commit -m "Documenta contratos pruebas modelo y despliegue de EVA4"
```

## Consultar y publicar

```bash
git for-each-ref --format="%(refname:short) %(objectname)" refs/heads/feature/
git log --oneline --graph --decorate --all
git push origin --all
```

Los commits originales siguen siendo validos; los nuevos hashes corresponden a las correcciones y merges. No se necesita force push. No subir .env, claves, bases locales ni respaldos temporales.
