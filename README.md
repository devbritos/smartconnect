# SmartConnect — Evaluación Sumativa IV

## Semillas completas para Apidog

El comando recomendado para escenarios nuevos es `python manage.py seed`.
Requiere habilitación explícita y contraseñas desde variables de entorno. Crea
100 registros por maestro, nueve cuentas, relaciones, RFID, lector simulado,
seis invitaciones y 38 intentos. Repetirlo conserva registros y credenciales.
Guía: [docs/SEMILLAS.md](docs/SEMILLAS.md). Colección sin secretos:
[docs/SmartConnect.seed.postman_collection.json](docs/SmartConnect.seed.postman_collection.json).

`seed_demo` se conserva como comando histórico por compatibilidad con las cuentas
anteriores; las secciones antiguas de este README describen ese conjunto.
`seed` utiliza el prefijo propio `seed_`/`SC-SEED` y no convierte ni reinicia
cuentas anteriores. No ejecutar semillas automáticamente en producción.

## Integración nueva: UID, QR y preparación de EC2

Estado y contratos: [docs/EVA4.md](docs/EVA4.md).
Ramas, comandos Git y hashes: [docs/RAMAS_EVA4.md](docs/RAMAS_EVA4.md).
Configuración de AWS: [docs/EC2.md](docs/EC2.md).
Integrantes: **Alan Rodriguez y Lukas Villagra**. Servidor: **Amazon Linux**, IP
**52.0.242.66**, BD **MariaDB** mediante backend MySQL. URL HTTPS: **pendiente**.
La integración está preparada localmente; no se ha desplegado desde este equipo.

Nuevas rutas: `/api/info/`, `/api/accesos/movil/`, `/api/accesos/uid/`,
`/api/accesos/invitacion/`, `/api/invitaciones/` y `/api/credenciales-rfid/`.
El canje QR es público, de uso único y registra su resultado. La imagen QR
requiere JWT del solicitante o del administrador del terreno. La apertura se simula.

Todos los listados usan `{count,next,previous,results}`, `page`, `page_size`
(10 por defecto, máximo 100) y `ordering`. Los administradores de terreno
gestionan su ámbito; el propietario administrador asigna personas a su vivienda.
La credencial administrativa global ya no permite gestionar terrenos ajenos.

Se confirmó MariaDB en EC2. El motor conserva `django.db.backends.mysql`,
compartido por MariaDB y MySQL. `.env.example` usa ese motor y puerto 3306.
Instalar `requirements-mysql.txt`, también para reproducir MariaDB localmente.
PostgreSQL queda como alternativa explícita con su motor/puerto y `requirements.txt`.
**No se convierte ni migra
información entre motores.** No modificar la BD real hasta revisar el plan.

Definir `DJANGO_SECRET_KEY` aleatoria y persistente en `.env` incluso en local;
sin ella el modo desarrollo genera una clave temporal por proceso y los tokens
no sobreviven reinicios. En EC2 usar `config.settings_produccion`, que exige
clave externa y fuerza DEBUG=False. `PROJECT_AUTHORS` recibe todos los nombres
separados por coma para `/api/info/`.

Las secciones siguientes describen la base acumulada; las reglas de la nueva
integración se detallan en EVA4.md cuando reemplazan un contrato anterior.

Las fechas de `/api/autorizaciones/` se envían y se muestran solo como
`AAAA-MM-DD`, sin horas. Ejemplo: `"fecha_inicio": "2026-12-03"`,
`"fecha_fin": "2026-12-31"`. Ambos días están incluidos según la zona
`America/Santiago`; se permite que inicio y fin sean el mismo día.
Internamente se conservan los campos de fecha y hora existentes, por lo que
este ajuste no requiere migraciones ni cambia las autorizaciones guardadas.

API Django REST que conserva los cuatro CRUD maestros (personas, terrenos,
viviendas y puntos de acceso), la asignación de personas a viviendas y el login
JWT. Agrega semillas reproducibles, autorización por punto de acceso e historial.
Implementación basada en `U3_Clase4_Semillas_Accesos_Historial_TI3041.pdf`.

## Instalación y carga

Desde PowerShell, con Python y MariaDB disponibles:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-mysql.txt
Copy-Item .env.example .env
# Editar .env con los datos de tu MariaDB y crear la base indicada.
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py runserver
```

Si `.env` ya existe, conservarlo. La aplicación carga `DB_NAME`, `DB_USER`,
`DB_PASSWORD`, `DB_HOST` y `DB_PORT` desde ese archivo. No subirlo al repositorio.

El comando crea **100 registros demo por cada tabla maestra**: personas,
terrenos, viviendas y puntos de acceso. Los datos existentes se conservan, por
lo que el total de una base previamente utilizada puede superar 100.
También crea credenciales administrativas, asignaciones de vivienda, un
trabajador sin vivienda, autorizaciones y 27 intentos iniciales. El historial
del primer administrador tiene 26 intentos, suficientes para tres páginas.

Repetir `seed_demo` no duplica esos datos ni cambia contraseñas o estados
existentes. Los identificadores se buscan por nombres demo estables; no se
suponen IDs consecutivos. La carga es transaccional. Las autorizaciones demo
duran un año desde la primera carga y no se renuevan al repetirla.

## Cuentas locales de demostración

Contraseña inicial común en una base nueva: `DemoSmartC-2026!`.
En esta base, `hec.residente` y `e.hidalgo` conservan sus contraseñas personalizadas;
repetir las semillas no las restablece. Las cuentas se reconocen por su RUT demo,
por lo que los antiguos nombres de login se actualizan sin crear otra persona.
Se puede personalizar con `seed_demo --password 'OtraClaveSegura-2026!'` o
la variable `SMARTC_DEMO_PASSWORD`, solo para cuentas que aún no existan.

| Usuario | Escenario |
| --- | --- |
| `demo_admin` | Administrador de los terrenos demo impares |
| `demo_admin_otro` | Administrador de los terrenos demo pares |
| `hec.residente` | Propietario administrador de una vivienda del primer terreno; autorizado al acceso 001, sin autorización al 002 |
| `e.hidalgo` | Trabajador del primer terreno, sin vivienda; autorizado al acceso 001 |
| `demo_sin_permiso` | Cuenta activa sin autorización de entrada |

Las otras 95 personas ficticias tienen contraseña inutilizable y sirven para
probar los maestros. Los accesos demo 001 y 002 pertenecen al **mismo terreno**;
eso demuestra que tener vínculo con ese terreno no autoriza todos sus puntos.
El acceso demo 006 pertenece a un terreno del otro administrador.
Al finalizar la carga se imprimen los IDs para las variables de Apidog.

## Contrato y explicación del código

Obtener un token mediante `POST /api/token/` con `username` y `password`.
Usar `Authorization: Bearer <access>` en las siguientes peticiones. Renovarlo
mediante `POST /api/token/refresh/` con `refresh`.

### Registrar el intento

`POST /api/intentos-acceso/`

```json
{"acceso": 12}
```

La identidad se obtiene exclusivamente de `request.user`. El servidor fija la
fecha, el resultado y el motivo; rechaza cualquier campo adicional, incluso si
lo envía un administrador. No se puede indicar otra persona ni forzar el resultado.

El servicio `access_control/services.py` comprueba que la persona está activa,
que el punto y su terreno están habilitados y que existe una autorización activa
para **esa persona y ese punto**, dentro de `fecha_inicio <= ahora <= fecha_fin`.
El vínculo de vivienda, el cargo de trabajador o el rol administrativo por sí
solos no permiten entrar. Tanto el permiso como el rechazo se guardan en
`RegistroAcceso`, junto con su motivo, dentro de una transacción.

Respuesta de ejemplo:

```json
{
  "id": 31,
  "persona": 6,
  "acceso": 12,
  "fecha": "2026-12-03T12:00:00Z",
  "resultado": "DENEGADO",
  "motivo": "Sin autorización activa y vigente para este punto."
}
```

Los IDs son ilustrativos. La operación registra una decisión; no controla un
portón físico. Un punto deshabilitado genera un intento denegado. Un ID inexistente
devuelve 404, porque no hay punto al que asociar el registro.

| HTTP | Significado |
| --- | --- |
| 201 | Intento guardado; el resultado puede ser `PERMITIDO` o `DENEGADO` |
| 400 | Falta acceso, dato inválido o campos que solo determina el servidor |
| 401 | Token ausente, inválido, vencido o usuario inactivo |
| 403 | Consulta de un intento existente fuera del alcance autorizado |
| 404 | Punto o intento inexistente |
| 405 | Se intenta modificar o eliminar el historial |
| 409 | Eliminación de un maestro protegido por registros relacionados |

### Consultar el historial

`GET /api/intentos-acceso/` (también disponible como `/api/historial/`, solo lectura).

Primero `registros_autorizados()` en `logs/views.py` limita la consulta a los
intentos propios y, si la persona administra terrenos, a los de esos terrenos.
Luego `get_queryset()` aplica los filtros solicitados. La credencial global
de administrador conserva los permisos del CRUD previo, pero no abre el
historial de terrenos ajenos. Ser propietario administrador de una vivienda
tampoco otorga acceso al historial de sus vecinos.

| Filtro | Valor |
| --- | --- |
| `persona` | ID de persona |
| `acceso` | ID del punto de acceso |
| `resultado` | `permitido` o `denegado` (también admite mayúsculas) |
| `desde`, `hasta` | Fecha y hora ISO 8601, límites inclusivos |
| `terreno` | ID del terreno (filtro adicional) |
| `page`, `page_size` | Página y tamaño; 10 por defecto, máximo 100 |

Ejemplo: `/api/intentos-acceso/?resultado=denegado&desde=2026-12-01T00:00:00Z&page=1`.
Para un día completo, usar sus límites con zona horaria, por ejemplo
`desde=2026-12-03T00:00:00-03:00&hasta=2026-12-03T23:59:59.999999-03:00`.
Al escribir una URL manualmente, codificar `+` como `%2B` en zonas horarias positivas.

La respuesta contiene `count`, `next`, `previous` y `results`. Se ordena por
`-fecha, -id` para desempatar de forma estable. Los filtros se combinan con AND
y nunca amplían permisos. Los IDs inválidos, fechas inválidas o rangos invertidos
devuelven 400. Un filtro válido sobre datos ajenos devuelve una lista vacía;
pedir directamente el detalle de un intento ajeno devuelve 403.
Ningún usuario puede modificar ni eliminar intentos por API.

### Autorizaciones y modelos

`/api/autorizaciones/` permite al administrador gestionar persona, punto,
vigencia y estado. Los usuarios comunes consultan solo sus autorizaciones.
El serializer y la base impiden intervalos con fecha final menor o igual a la
inicial. Se corrigieron `AutorizacionAcceso` y `TrabajadorTerreno`, antes
declarados como funciones, para que Django cree sus tablas mediante migraciones.
Las referencias del historial usan `PROTECT` para conservar trazabilidad.
El diagrama actualizado está en [docs/ER.md](docs/ER.md).

## Demostración en Apidog

Importar [docs/SmartConnect.postman_collection.json](docs/SmartConnect.postman_collection.json)
usando la importación de colecciones Postman de Apidog. Contiene peticiones y
descripciones de los resultados esperados, sin tokens ni contraseñas guardados.
Guía detallada: [docs/DEMOSTRACION.md](docs/DEMOSTRACION.md).

## Pruebas y entrega

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.settings_pruebas
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_pruebas
.\.venv\Scripts\python.exe manage.py check
```

Las pruebas automatizadas usan SQLite en memoria y comprueban los escenarios
de la pauta, la repetición de semillas, la protección del historial y el alcance
de administradores, además de conservar los tests de los CRUD y la asignación.
La demostración manual en Apidog se ejecuta con el servidor local y PostgreSQL.

La pauta solicita entregar URL del repositorio y hash del commit revisado.
El remoto configurado es `https://github.com/devbritos/smartconnect`.
Este directorio inicialmente no tenía commits: al preparar la entrega, incluir
la URL y obtener el hash del commit revisado con `git rev-parse HEAD`.
