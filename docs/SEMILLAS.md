# Semillas completas de SmartConnect

## Alcance y decisiones

Se revisaron Persona, Credencial, Terreno, Vivienda, PersonaVivienda,
TrabajadorTerreno, PuntosAcceso, AutorizacionAcceso, CredencialRFID,
DispositivoLector, Invitacion, CambioDuracion y RegistroAcceso, junto con
los servicios de ingreso y permisos. Ya existía `seed_demo`; se conserva para
no afectar las cuentas anteriores y las demostraciones que dependen de ellas.

`seed` prepara el conjunto ampliado y seguro. Usa identidades reservadas
`seed_*`, correos `scseed-*@example.invalid`, RUT ficticios del rango 91000001–
91000100 con dígito verificador, y nombres de recursos `SC-SEED-*`.
No transforma cuentas existentes ni cambia modelos o migraciones.

## Ejecución explícita en una base de demostración

Revisar primero el destino de la conexión y aplicar las migraciones del proyecto.
Para MariaDB instalar `requirements-mysql.txt`; para PostgreSQL configurar
`DB_ENGINE=django.db.backends.postgresql` y sus datos de conexión.
No publicar `.env` ni sus valores. No conectar este proceso a una BD de producción.

Configurar en el entorno o en el `.env` local protegido:

| Variable | Uso |
|---|---|
| `SMARTC_SEED_ENABLED` | `1` habilita explícitamente las semillas; el ejemplo viene deshabilitado |
| `SMARTC_SEED_PASSWORD` | Contraseña privada para las nueve cuentas nuevas; debe pasar los validadores Django |
| `SMARTC_SEED_READER_KEY` | Clave privada del lector nuevo; mínimo 24 caracteres |

No existen contraseñas predeterminadas ni opciones de contraseña por argumento.
Las nueve cuentas comparten inicialmente la contraseña de prueba proporcionada.
No reutilizar contraseñas personales; las otras 91 cuentas tienen contraseña
inutilizable. Para cuentas existentes, una variable nueva **no cambia su clave**.

```bash
python manage.py seed
```

El comando falla sin habilitación, con secretos ausentes o con contraseña inválida,
y devuelve un error claro si hay colisiones de identidad o relaciones ambiguas.
Una validación fallida indica el modelo/campo y códigos seguros como
`password_too_short`, `password_too_common` o `unique`, sin incluir el valor
rechazado. No hace falta compartir `.env` ni usar `--traceback` para diagnosticarla.
La operación completa usa `transaction.atomic`: un conflicto revierte toda la carga.
El resumen muestra creados/existentes por modelo, usuarios e IDs reales, sin claves,
tokens, hashes de contraseña ni códigos QR. No se deben suponer IDs consecutivos.

## Cantidades en una base inicialmente vacía

| Modelo | Registros |
|---|---:|
| Persona | 100 |
| Terreno | 100 |
| Vivienda | 100 |
| PuntosAcceso | 100 |
| PersonaVivienda | 95 |
| TrabajadorTerreno | 2 |
| AutorizacionAcceso | 97 |
| Credencial | 3 |
| CredencialRFID | 2 |
| DispositivoLector | 1 |
| Invitacion | 6 |
| RegistroAcceso | 38 |

Los registros ajenos se conservan, por lo que el total puede superar estas cifras.
Si antes se ejecutó `seed_demo`, cada conjunto aporta sus 100 registros por maestro;
esto es coexistencia intencional, no duplicación al repetir `seed`.

## Usuarios y roles

Todos los nombres corresponden a personas ficticias; ninguna cuenta se hace
superusuario ni staff. Administrar un terreno no autoriza por sí solo un ingreso.

| Usuario | Rol y relaciones | Prueba principal |
|---|---|---|
| `seed_admin` | Administrador de terrenos impares; credencial ADMINISTRADOR | Gestiona terreno principal, duración y autorizaciones; consulta su historial |
| `seed_admin_otro` | Administrador de terrenos pares | Rechaza acceso a invitaciones/gestión del terreno principal |
| `seed_propietario_admin` | PROPIETARIO_ADMINISTRADOR de vivienda 001; autorizado en acceso 001 | Invita a amigos y asigna personas en su vivienda; móvil permitido 001, denegado 002 |
| `seed_propietario` | PROPIETARIO de vivienda 002; autorizado en acceso 002 | No invita ni administra vecinos |
| `seed_arrendatario` | ARRENDATARIO de vivienda 001; autorizado en acceso 001 | Ingreso autorizado, sin permiso para invitar |
| `seed_conviviente` | CONVIVIENTE de vivienda 001; autorizado en acceso 002 | Consulta e ingreso propios; sin gestión administrativa |
| `seed_trabajador` | Trabajo de mantención en terreno principal, **sin vivienda**; autorizado en acceso 001 | UID/móvil permitido sin ser residente |
| `seed_operador` | Credencial OPERADOR y trabajo en terreno principal; autorizado en acceso 001 | Consulta puntos/terreno propios, gestión de maestros rechazada |
| `seed_sin_permiso` | Cuenta activa sin autorización ni vivienda | Móvil denegado |

Operador usa los vínculos existentes: no se añade un nuevo sistema de permisos.
Puede consultar su persona, su terreno y sus puntos. Sin vínculo de vivienda no
obtiene acceso a listados de viviendas ni a todos los residentes; tampoco al
historial completo del terreno. No confundir la credencial de rol con una tarjeta RFID.

Las viviendas 001 y 002 y los accesos 001 y 002 pertenecen al mismo terreno.
Los números indican los nombres SC-SEED, **no las claves primarias**.
Desde el registro 010 se crean ocupantes, viviendas y autorizaciones relacionadas
con los terrenos correspondientes. Dos administradores permiten probar aislamiento.

## Variables para Apidog

Importar `SmartConnect.seed.postman_collection.json` como colección Postman.
Configurar las variables privadas en un entorno local de Apidog; la colección
del repositorio contiene todas sus variables de secretos vacías.

| Variable | Obtener desde |
|---|---|
| `base_url` | URL local o URL HTTPS real de la API, sin `/` al final |
| `seed_password` | Valor privado usado al crear las cuentas; nunca del resumen |
| `token_admin`, `token_propietario_admin`, `token_trabajador`, `token_operador` | `access` de los respectivos login |
| `acceso_permitido` | ID del SC-SEED-001 Portón vehicular, impreso en resumen |
| `acceso_denegado` | ID del SC-SEED-002 Puerta peatonal, impreso en resumen |
| `acceso_otro_terreno` | ID del punto SC-SEED-010 en terreno del otro administrador |
| `terreno_propio`, `terreno_ajeno` | IDs impresos; el ajeno corresponde al segundo terreno |
| `vivienda_propia`, `vivienda_vecina` | IDs impresos; ambas en el terreno principal |
| `lector_id` | ID impreso del lector del portón vehicular |
| `lector_clave` | Valor privado de SMARTC_SEED_READER_KEY de la primera carga |
| `qr_vigente_id`, `qr_vencida_id`, `qr_revocada_id`, `qr_utilizada_id`, `qr_ajustable_id`, `qr_puerta_incorrecta_id` | IDs impresos de las seis invitaciones |
| `codigo_qr_*` | GET privado de la invitación correspondiente; copiar `codigo_qr` sin exportarlo |
| `invitacion_nueva_id`, `codigo_qr_nuevo` | Respuesta de una invitación nueva por API |

Login: `POST /api/token/`, con username y password. En rutas JWT usar
`Authorization: Bearer <access>`. Obtener cada código con
`GET /api/invitaciones/{id}/` usando el solicitante o administrador del terreno.
Conocer un ID no permite obtener la imagen ni el código sin autorización.
No incluir tokens, contraseñas, claves de lector o QR activos en exportaciones.

## Seis pruebas de ingreso

| Caso | Petición | Esperado |
|---|---|---|
| UID permitido | POST `/api/accesos/uid/`, uid `SC-SEED-RFID-ACTIVA`, acceso permitido; encabezado `Authorization: Device <lector_id>:<lector_clave>` | 201, PERMITIDO; persona seed_trabajador |
| UID bloqueado | Mismo lector, uid `SC-SEED-RFID-BLOQUEADA` | 201, DENEGADO; titular identificado |
| Móvil permitido | POST `/api/accesos/movil/`, JWT seed_propietario_admin y acceso permitido | 201, PERMITIDO |
| Móvil denegado | Mismo JWT, acceso denegado | 201, DENEGADO aunque pertenece al mismo terreno |
| QR permitido | POST público `/api/accesos/invitacion/`, codigo_qr de una invitación vigente y acceso permitido | 201, permitido; consume el código |
| QR reutilizado | Repetir exactamente el canje anterior | 201, denegado sin datos personales |

Los UID son identificadores ficticios para el lector simulado, no claves del
dispositivo. Un JWT de residente no sustituye la autenticación Device.
Para QR solo se entregan datos mínimos del invitado después de un canje permitido.
El historial no almacena código QR ni token. Ningún permiso simula apertura física real.

## Invitaciones y duración

Las seis invitaciones tienen nombres ficticios con sufijo SC-SEED del escenario:

- `vigente`: primera emisión hace 5 minutos; duración de 30 minutos.
- `vencida`: emisión hace 60 minutos; vencimiento 30 minutos después de emisión.
- `revocada`: emisión hace 5 minutos; revocada un minuto después.
- `utilizada`: se consume por el servicio de canje y tiene un segundo intento denegado.
- `ajustable`: vigente para probar modificación de duración como seed_admin.
- `puerta_incorrecta`: usar primero el acceso denegado; debe rechazar sin consumir.

Las fechas anteriores se refieren a la **primera carga**, no se recalculan al repetir.
El servidor calcula estados; no se asigna un campo estado inexistente en Invitacion.
El consumo de la invitación utilizada y sus intentos se hace por el servicio real
en una misma transacción. Las invitaciones históricas no se publican como fixtures
con códigos conocidos: todos los códigos se generan aleatoriamente en la base.

Las invitaciones vigentes duran unos 25 minutos después de la carga. Si ya
vencieron o se usaron, crear otras por API; el comando no las reactiva.

Probar con JWT de `seed_propietario_admin`:

```http
POST /api/invitaciones/
Content-Type: application/json

{"nombre_invitado":"Francisca Herrera","acceso":<acceso_permitido>}
```

Debe aplicar 30 minutos inicialmente. Cambiar el predeterminado como seed_admin:

```http
PATCH /api/terrenos/<terreno_propio>/duracion-invitaciones/
Content-Type: application/json

{"duracion_minutos":60}
```

Solo las invitaciones nuevas cambian. Ajustar una invitación vigente como seed_admin:

```http
PATCH /api/invitaciones/<qr_ajustable_id>/duracion/
Content-Type: application/json

{"duracion_minutos":90}
```

Conservar emisión y código; verificar nuevo vencimiento y registro CambioDuracion
con actor, fecha, duración anterior y nueva. Solicitante no administrador recibe
403 al ajustar duración. La duración 0, vencida, revocada o consumida se rechaza.
Para revocar una invitación propia vigente: POST `/api/invitaciones/{id}/revocar/`.
Para crear otra, usar un nuevo nombre/solicitud por API; no cambiar los fixtures
ni acortar manualmente las vigencias de las autorizaciones para estas pruebas.

## Historial y ordenamiento

Los primeros 30 intentos alternan móvil permitido/denegado del propietario
administrador, más UID y QR permitidos/denegados. Hay un intento en un terreno
del segundo administrador para demostrar aislamiento. Las marcas SC-SEED de
motivo identifican exclusivamente los intentos de la carga; la decisión inicial
proviene del servicio real, no de un resultado inventado por el comando.

Como seed_admin o seed_propietario_admin consultar:

```text
/api/historial/?page=1&page_size=10&ordering=fecha
/api/historial/?page=2&page_size=10&ordering=fecha
/api/historial/?page=1&page_size=10&ordering=-fecha
```

Hay al menos tres páginas. ID desempata fechas iguales. Los permisos se aplican
antes de ordenar/paginar. Como seed_admin_otro, el historial del terreno principal
no se muestra. Los filtros y detalles respetan los permisos existentes.

## Idempotencia, restricciones y límites

- Todo se ejecuta en una transacción. Se usa get_or_create con claves estables.
- No se elimina nada ni se usa update_or_create para restablecer cuentas.
- Se rechazan identidades reservadas ocupadas por otros RUT/correos, relaciones
  incompatibles e identificadores ambiguos; los cambios parciales se revierten.
- No se escribe `PersonaVivienda.vinculo_activo`: GeneratedField lo calcula.
  La unicidad activa se conserva y los intervalos cumplen fecha_fin > fecha_inicio.
- Las duraciones son positivas y el vencimiento corresponde a emisión + duración.
- Las contraseñas se validan y se guardan con set_password; el lector usa hash.
- Los intentos se identifican por marcas estables en motivo; los existentes no
  se regeneran ni se cuentan intentos ajenos como si fueran de la carga.
- Las autorizaciones duran un año inicialmente; repetir no renueva vigencias.
- Si se alteran estados o relaciones por API, las semillas no reparan ni deshacen
  la demostración. Conservar el resumen de la primera carga.
- No se garantiza ejecutar dos procesos seed simultáneos: algunos modelos no
  tienen claves naturales únicas. Ejecutar una carga por vez, sin cambiar el esquema.

## Verificación en una BD aislada

```bash
python manage.py test core.test_seed --settings=config.settings_pruebas --noinput
python manage.py makemigrations --check --dry-run --settings=config.settings_pruebas
```

Las pruebas generan secretos efímeros, ejecutan seed dos veces y comparan todos
los campos de todos los modelos del dominio: cantidades, IDs, hashes, códigos,
fechas, relaciones y estados. También prueban rollback, coexistencia con
seed_demo, conservación de datos ajenos, GeneratedField, ingreso UID/móvil/QR,
autoridad de duración, operador y paginación real de API.
`settings_pruebas` usa SQLite en memoria, sin escribir en la base configurada
para el servidor. No se ejecutaron semillas en producción.

Para verificar además MariaDB 10.11+ o PostgreSQL, configurar una conexión de
**pruebas** con permiso para crear la BD separada `test_<DB_NAME>` y ejecutar:

```bash
python manage.py test core.test_seed --settings=config.settings_pruebas_integracion --noinput
```

No asignar `TEST.NAME` a la base de producción. Las pruebas usan ORM portable,
sin SQL de un motor específico; la comprobación contra ambos motores reales
debe hacerse en esos entornos. En esta estación Docker no tiene un daemon activo.
