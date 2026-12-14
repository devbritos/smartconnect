# Integración de la Evaluación Sumativa IV

La pauta se usa como especificación del producto. Las instrucciones de entrega
del documento no autorizan publicar el repositorio, modificar AWS ni inventar
evidencias. Los cambios de esta integración están en la rama `feat/eva4-accesos-qr`.

## Estado de los requisitos

| Requisito | Estado local | Falta para cerrar |
|---|---|---|
| Cuatro maestros, JWT y semillas | Existentes, ampliados y probados | Evidencia remota |
| Permisos por terreno/vivienda/acceso | Integrados | Revisión con cuentas reales |
| Móvil | Alias `/api/accesos/movil/`, conserva ruta anterior | Evidencia AWS |
| UID | Tarjetas únicas, lector con clave hash y puerta fija | Provisionar lector en EC2 |
| QR | Creación, SVG, canje público único, revocación, duración y auditoría | Prueba concurrente con MySQL/PostgreSQL |
| Info pública | Implementada con Alan Rodriguez y Lukas Villagra | Evidencia remota |
| Paginación/ordenamiento | Todas las colecciones | Capturas de dos páginas en AWS |
| Errores JSON | 404 de ruta probado con DEBUG=False | Capturas remotas |
| Despliegue | Amazon Linux, MariaDB e IP 52.0.242.66 confirmados; settings y plantillas preparadas | Versiones, dominio, TLS y comprobación en EC2 |
| Informe | Documentación técnica de integración, autores confirmados | Sección, capturas AWS y PDF definitivo |
| Git | Rama local creada | Revisión del diff, commit y PR |

## Rutas y contratos

Todas las rutas protegidas usan `Authorization: Bearer <access>`, excepto UID,
que requiere `Authorization: Device <id>:<clave>`. La ruta QR de canje no exige
JWT ni interpreta un token enviado. `GET /api/info/` también es pública.

| Método | Ruta | Permiso y datos |
|---|---|---|
| POST | `/api/token/` | Público: username y password; devuelve access y refresh |
| POST | `/api/token/refresh/` | Público: refresh; devuelve access |
| GET | `/api/info/` | Público, objeto sin paginar |
| GET/POST | `/api/personas/` | JWT; consulta propia/ámbito y gestión administrativa |
| GET/POST | `/api/terrenos/` | JWT; terrenos relacionados y gestión propia |
| GET/POST | `/api/viviendas/` | JWT; ámbito contextual |
| GET/POST | `/api/acceso/` | JWT; puntos del ámbito contextual |
| GET/PUT/PATCH/DELETE | rutas anteriores + `{id}/` | Detalle y gestión dentro del ámbito |
| POST | `/api/viviendas/{id}/asignar-persona/` | Admin del terreno o propietario administrador de esa vivienda: persona y rol |
| GET/POST y detalle GET/PUT/PATCH/DELETE | `/api/autorizaciones/` | Consulta propia/admin del terreno; gestión admin del terreno |
| GET/POST y detalle GET/PUT/PATCH/DELETE | `/api/credenciales-rfid/` | Consulta propia/ámbito, gestión admin; persona, uid y estado |
| POST | `/api/accesos/movil/` | JWT: solo acceso |
| POST | `/api/accesos/uid/` | Device: uid y acceso; puerta debe coincidir con lector |
| POST | `/api/invitaciones/` | JWT: nombre_invitado y acceso, sin duración |
| GET | `/api/invitaciones/` y `/{id}/` | Solo solicitante o admin del terreno |
| GET | `/api/invitaciones/{id}/qr/` | Mismo permiso; imagen SVG, codifica codigo_qr |
| POST | `/api/invitaciones/{id}/revocar/` | Solicitante o admin del terreno, invitación vigente |
| PATCH | `/api/invitaciones/{id}/duracion/` | Solo admin del terreno: duracion_minutos |
| PATCH | `/api/terrenos/{id}/duracion-invitaciones/` | Solo admin del terreno: duracion_minutos |
| POST | `/api/accesos/invitacion/` | Público: codigo_qr y acceso |
| GET | `/api/historial/` y `/{id}/` | Intentos propios, de invitaciones propias o de terrenos administrados |
| GET/POST | `/api/intentos-acceso/` | GET historial; POST alias móvil existente |

Se conservan las rutas históricas de los cuatro maestros. Ningún evento admite PUT, PATCH o DELETE.
Un superusuario técnico conserva administración global de maestros; **la gestión
de invitaciones y duración exige los vínculos contextuales**, incluso para él.
La credencial ADMINISTRADOR anterior no abre terrenos ajenos.

### Ejemplos

```http
POST /api/accesos/movil/
Authorization: Bearer <access>
Content-Type: application/json

{"acceso": 12}
```

201 devuelve id del intento, persona, acceso, fecha, medio, resultado y motivo.
UID usa `{ "uid": "DEMO-UID-TRABAJADOR", "acceso": 12 }` con la credencial de lector.
Un UID desconocido o bloqueado produce 201 DENEGADO; un JWT en esta ruta da 401.
Los medios, identidades, fechas y resultados nunca se toman de campos del cliente.
El lector, la cercanía móvil y la apertura física son simulados.

```http
POST /api/invitaciones/
Authorization: Bearer <access>
Content-Type: application/json

{"nombre_invitado":"Camila Soto","acceso":12}
```

201 devuelve id, solicitante, nombre_invitado, acceso, emitida_en,
duracion_minutos (30 inicialmente), vence_en, estado, link_qr y codigo_qr.
El propietario administrador necesita vínculo activo en vivienda activa de ese
terreno y autorización vigente para **esa puerta**. Un arrendatario, propietario
normal o trabajador no invita por defecto. El administrador del terreno puede
invitar en sus accesos activos. Las cuentas comunes no eligen duración.

```http
POST /api/accesos/invitacion/
Content-Type: application/json

{"codigo_qr":"<codigo obtenido privadamente>","acceso":12}
```

201 devuelve intento_id, resultado y motivo. Solo un canje permitido incluye
nombre del invitado, acceso e invitacion_estado. Los rechazos no incluyen datos
personales. Una puerta incorrecta, el GET de detalle o la imagen no consumen QR.
Un código desconocido crea un intento con persona/invitación NULL.

`PATCH .../duracion/` recibe `{"duracion_minutos":60}`: mantiene emitida_en y el
código, recalcula vence_en y audita actor/fecha/antes/después. Rango: 1–1440
minutos (hasta un día). Rechaza duraciones no positivas, vencimientos en el pasado
e invitaciones vencidas, revocadas o consumidas. Cambiar el predeterminado solo
afecta nuevas invitaciones. No existe actualización libre de invitaciones.

## Colecciones

Respuesta uniforme: `{count,next,previous,results}`. `page` comienza en 1;
`page_size` vale 10, máximo 100. `ordering` admite campos separados por coma,
con `-` para descendente. Los permisos reducen los datos antes del orden y la página.

| Colección | Orden predeterminado | Campos para ordenar |
|---|---|---|
| Personas | id | id, username, first_name |
| Terrenos/viviendas/puntos | id | id, nombre |
| Autorizaciones | id | id, fecha_inicio, fecha_fin |
| RFID | id | id, uid, estado |
| Invitaciones | -emitida_en,-id | id, emitida_en, vence_en, nombre_invitado |
| Historial | -fecha,-id | id, fecha, resultado, medio, persona, punto_acceso |

ID desempata los órdenes personalizados. Por ejemplo:
`/api/acceso/?ordering=nombre&page_size=5&page=1`, luego `page=2`, y cambiar a
`ordering=-nombre`. En el historial se conservan filtros persona, acceso,
terreno, resultado, desde y hasta; sirven para localizar evidencia sin ampliar
permisos. Ver README para los formatos de fecha. No se agregan filtros arbitrarios.

## Respuestas y validaciones

| HTTP | Significado |
|---|---|
| 200 | Consulta o gestión correcta |
| 201 | Recurso o intento creado; un intento puede ser denegado |
| 204 | Maestro eliminado |
| 400 | Cuerpo inválido, asociación inexistente, nombre corto, UID duplicado o duración inválida |
| 401 | Falta JWT/lector válido |
| 403 | Acción sin autoridad (incluye lector usado en otra puerta) |
| 404 | Objeto no visible/inexistente o ruta inexistente; JSON con DEBUG=False |
| 405 | Operación no admitida, por ejemplo editar historial |
| 409 | Eliminación protegida por relaciones |
| 429 | Límite de canjes por IP |

Nombres de terrenos/viviendas/puntos/invitados, username y nombres personales
enviados requieren al menos 3 caracteres. Se conservan cuentas históricas y
campos personales opcionales. Estado usa booleanos, roles choices, FK verifican
asociaciones y UID tiene índice único. Las contraseñas se validan y guardan como
hash; los lectores también. Códigos QR aleatorios de 32 bytes de entropía.
Solo solicitante/admin puede obtenerlos; no se exportan en el historial.

## Verificación reproducible

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.settings_pruebas
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run --settings=config.settings_pruebas
```

La suite usa una BD SQLite en memoria. La prueba concurrente se omite si el motor
no soporta `SELECT FOR UPDATE`; ejecutar además contra una BD de pruebas real
según [EC2.md](EC2.md). No presentar esa omisión como una prueba superada.
Las semillas agregan dos tarjetas ficticias reproducibles sin modificar las
existentes: DEMO-UID-TRABAJADOR (activa) y DEMO-UID-BLOQUEADA (bloqueada).
El lector se provisiona por comando, nunca con una clave universal de semillas.

Se detectó además una migración ausente para la columna generada de vínculos
activos de vivienda: la migración nueva la incorpora y conserva unicidad por
persona/vivienda activa también en MySQL. Revisar posibles duplicados previos
antes de migrar una BD que ya se haya usado con restricciones parciales ignoradas.

## Cierre pendiente

Autores confirmados: Alan Rodriguez y Lukas Villagra. EC2: Amazon Linux,
MariaDB, 52.0.242.66. Falta sección y acceso operativo a la API con HTTPS. El informe
final debe incluir los 13 apartados de la pauta, ER y modelo físico actualizados,
capturas remotas, aportes, PR y hash. La documentación local y las pruebas no
reemplazan esas evidencias. [EC2.md](EC2.md) contiene los pasos y la configuración
preparada; [ER.md](ER.md) explica las entidades y [MODELO_FISICO.md](MODELO_FISICO.md)
lista tablas, columnas, claves y restricciones generadas desde los modelos.
