# Modelo físico declarado por Django

Diccionario generado desde `_meta`, con nombres reales de tablas y columnas.
Incluye claves, nulabilidad, longitudes, índices y restricciones. Las migraciones
son la fuente ejecutable del esquema. EC2 usa MariaDB mediante el backend MySQL;
los tipos mostrados son los campos Django, cuya traducción SQL depende del motor.
No representa una inspección de la base de producción ni confirma sus migraciones.

Regenerar con `python scripts/exportar_modelo_fisico.py`.

## `users_persona`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| password | CharField(128) | No | — |
| last_login | DateTimeField | Sí | — |
| is_superuser | BooleanField | No | — |
| username | CharField(150) | No | UNIQUE |
| first_name | CharField(150) | No | — |
| last_name | CharField(150) | No | — |
| is_staff | BooleanField | No | — |
| is_active | BooleanField | No | — |
| date_joined | DateTimeField | No | — |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| creada_por_id | ForeignKey | Sí | INDEX; FK → users_persona.id; SET_NULL |
| rut | CharField(12) | No | UNIQUE |
| email | CharField(254) | No | UNIQUE |
| telefono | CharField(20) | Sí | — |

- Relación M:N `groups` mediante `users_persona_groups`, administrada por Django.
- Relación M:N `user_permissions` mediante `users_persona_user_permissions`, administrada por Django.

Orden de modelo: `según vista API (id por defecto)`.

## `users_credencial`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| persona_id | OneToOneField | No | UNIQUE; FK → users_persona.id; CASCADE |
| tipo | CharField(50) | No | — |
| estado | BooleanField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `properties_terreno`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| duracion_invitacion_minutos | PositiveIntegerField | No | — |
| nombre | CharField(100) | No | — |
| ubicacion | CharField(200) | No | — |
| estado | BooleanField | No | — |
| administrador_id | ForeignKey | No | INDEX; FK → users_persona.id; PROTECT |

- `terreno_duracion_1_1440`: `<CheckConstraint: condition=(AND: ('duracion_invitacion_minutos__gte', 1), ('duracion_invitacion_minutos__lte', 1440)) name='terreno_duracion_1_1440'>`

Orden de modelo: `según vista API (id por defecto)`.

## `properties_vivienda`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| terreno_id | ForeignKey | No | INDEX; FK → properties_terreno.id; CASCADE |
| nombre | CharField(100) | No | — |
| numero | CharField(200) | No | — |
| tipo | CharField(100) | No | — |
| estado | BooleanField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `properties_personavivienda`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| persona_id | ForeignKey | No | INDEX; FK → users_persona.id; CASCADE |
| vivienda_id | ForeignKey | No | INDEX; FK → properties_vivienda.id; CASCADE |
| rol | CharField(30) | No | — |
| estado | BooleanField | No | — |
| vinculo_activo | IntegerField | Sí | GENERATED STORED: CASE WHEN estado THEN 1 ELSE NULL END |

- `persona_vivienda_activa_unica`: `<UniqueConstraint: fields=('persona', 'vivienda', 'vinculo_activo') name='persona_vivienda_activa_unica'>`

Orden de modelo: `según vista API (id por defecto)`.

## `properties_trabajadorterreno`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| terreno_id | ForeignKey | No | INDEX; FK → properties_terreno.id; CASCADE |
| persona_id | ForeignKey | No | INDEX; FK → users_persona.id; CASCADE |
| fecha_inicio | DateTimeField | No | — |
| fecha_fin | DateTimeField | No | — |
| cargo | CharField(100) | No | — |
| estado | BooleanField | No | — |

- `trabajador_intervalo_valido`: `<CheckConstraint: condition=(AND: ('fecha_fin__gt', F(fecha_inicio))) name='trabajador_intervalo_valido'>`

Orden de modelo: `según vista API (id por defecto)`.

## `access_control_puntosacceso`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| terreno_id | ForeignKey | No | INDEX; FK → properties_terreno.id; CASCADE |
| nombre | CharField(100) | No | — |
| tipo | CharField(100) | No | — |
| estado | BooleanField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `access_control_autorizacionacceso`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| persona_id | ForeignKey | No | INDEX; FK → users_persona.id; CASCADE |
| punto_acceso_id | ForeignKey | No | INDEX; FK → access_control_puntosacceso.id; CASCADE |
| fecha_inicio | DateTimeField | No | — |
| fecha_fin | DateTimeField | No | — |
| estado | BooleanField | No | — |

- `autorizacion_intervalo_valido`: `<CheckConstraint: condition=(AND: ('fecha_fin__gt', F(fecha_inicio))) name='autorizacion_intervalo_valido'>`

Orden de modelo: `según vista API (id por defecto)`.

## `access_control_credencialrfid`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| persona_id | ForeignKey | No | INDEX; FK → users_persona.id; PROTECT |
| uid | CharField(128) | No | UNIQUE |
| estado | BooleanField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `access_control_dispositivolector`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| nombre | CharField(100) | No | — |
| acceso_id | ForeignKey | No | INDEX; FK → access_control_puntosacceso.id; PROTECT |
| clave_hash | CharField(128) | No | — |
| estado | BooleanField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `access_control_invitacion`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| created_at | DateTimeField | No | — |
| updated_at | DateTimeField | No | — |
| solicitante_id | ForeignKey | No | INDEX; FK → users_persona.id; PROTECT |
| nombre_invitado | CharField(150) | No | — |
| acceso_id | ForeignKey | No | INDEX; FK → access_control_puntosacceso.id; PROTECT |
| codigo_qr | CharField(64) | No | UNIQUE |
| emitida_en | DateTimeField | No | — |
| duracion_minutos | PositiveIntegerField | No | — |
| vence_en | DateTimeField | No | — |
| utilizada_en | DateTimeField | Sí | — |
| revocada_en | DateTimeField | Sí | — |

- `invitacion_duracion_1_1440`: `<CheckConstraint: condition=(AND: ('duracion_minutos__gte', 1), ('duracion_minutos__lte', 1440)) name='invitacion_duracion_1_1440'>`

Orden de modelo: `según vista API (id por defecto)`.

## `access_control_cambioduracion`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| terreno_id | ForeignKey | No | INDEX; FK → properties_terreno.id; PROTECT |
| invitacion_id | ForeignKey | Sí | INDEX; FK → access_control_invitacion.id; PROTECT |
| actor_id | ForeignKey | No | INDEX; FK → users_persona.id; PROTECT |
| fecha | DateTimeField | No | — |
| anterior | PositiveIntegerField | No | — |
| nueva | PositiveIntegerField | No | — |


Orden de modelo: `según vista API (id por defecto)`.

## `logs_registroacceso`

| Columna | Tipo declarado | NULL | Claves / índice / referencia |
|---|---|---|---|
| id | BigAutoField | No | PK |
| persona_id | ForeignKey | Sí | INDEX; FK → users_persona.id; PROTECT |
| punto_acceso_id | ForeignKey | No | INDEX; FK → access_control_puntosacceso.id; PROTECT |
| operador_id | ForeignKey | Sí | INDEX; FK → users_persona.id; PROTECT |
| fecha | DateTimeField | No | INDEX |
| resultado | CharField(10) | No | INDEX |
| motivo | CharField(200) | No | — |
| medio | CharField(5) | No | — |
| invitacion_id | ForeignKey | Sí | INDEX; FK → access_control_invitacion.id; PROTECT |
| nombre_invitado | CharField(150) | No | — |
| solicitante_id | ForeignKey | Sí | INDEX; FK → users_persona.id; PROTECT |


Orden de modelo: `['-fecha', '-id']`.

## Restricciones y estados del negocio

- Persona: username, RUT y email únicos; claves de cuenta almacenadas como hash.
- PersonaVivienda: UNIQUE(persona_id, vivienda_id, vinculo_activo). El valor generado NULL permite vínculos históricos inactivos.
- Autorizaciones y trabajos: CHECK fecha_fin > fecha_inicio.
- Terreno e invitación: CHECK duración entre 1 y 1440 minutos.
- RFID: UID único. Lector: FK a una sola puerta y clave hash; no se utiliza MAC.
- QR: código único aleatorio; emisión, vencimiento, utilización y revocación en columnas separadas.
- El estado de invitación se calcula; no existe columna estado editable.
- RegistroAcceso: fecha y hora del servidor, persona nullable para QR/UID desconocido; no almacena token ni código.
- PROTECT conserva trazabilidad de intentos, invitaciones y auditoría.
- Las tablas de auth, sesiones y administración se crean con las migraciones de Django.
