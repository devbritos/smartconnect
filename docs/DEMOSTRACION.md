# Guía de demostración y explicación

## Preparar

1. Ejecutar migraciones y `seed_demo` como indica el README.
2. Volver a ejecutar `seed_demo`: no deben multiplicarse los datos.
3. Anotar los IDs impresos: `acceso_permitido`, `acceso_denegado`,
   `acceso_otro_terreno`, `persona_residente`, `terreno_propio` y `terreno_ajeno`.
4. Iniciar `manage.py runserver` e importar la colección en Apidog.
5. Crear variables locales con esos nombres y `base_url=http://127.0.0.1:8000`.
   Completar `demo_password` con la contraseña demo local del README.
   Para los logins de `hec.residente` y `e.hidalgo`, completar respectivamente
   `password_residente` y `password_trabajador` con sus contraseñas locales actuales.
6. Ejecutar cada login y copiar su `access` a la variable correspondiente:
   `token_residente`, `token_trabajador`, `token_sin_permiso`, `token_admin`
   o `token_admin_otro`. No guardar los tokens al exportar la colección.

## Escenarios obligatorios

| Petición de la colección | Qué mostrar |
| --- | --- |
| Residente permitido | 201, `PERMITIDO`, persona del token |
| Residente denegado en otro punto | 201, `DENEGADO`, mismo terreno y sin autorización a ese punto |
| Trabajador permitido | 201, `PERMITIDO`, sin filas de vivienda para ese trabajador |
| Usuario sin permiso | 201, `DENEGADO` y motivo |
| Sin token | 401, sin crear un intento |
| Falta acceso | 400, sin crear un intento |
| Acceso inexistente | 404, sin crear un intento |
| Forzar persona o resultado | 400, identidad y decisión protegidas |
| Historial residente | Solo sus registros, aunque sea propietario administrador de vivienda |
| Historial trabajador | Solo sus registros |
| Admin página 1 y página 2 | 10 filas por página, orden descendente y enlaces de paginación |
| Admin filtros combinados | Solo coincidencias dentro de sus terrenos |
| Admin terreno ajeno | `count: 0`; la credencial global no amplía ese alcance |
| Segundo administrador | Solo sus terrenos y sus propios intentos |
| Alterar o borrar intento | 405 y registro conservado |

La carga inicial genera 26 registros del primer administrador y uno del segundo.
Las nuevas operaciones incrementan el total; no esperar un conteo fijo después
de ejecutar las peticiones. Los IDs de intento para detalle/PATCH/DELETE se
copian manualmente del historial a `intento_propio` e `intento_ajeno`.
Consultar directamente `intento_ajeno` como residente debe responder 403.

## Mostrar persistencia en PostgreSQL

Abrir `manage.py dbshell` o el gestor de PostgreSQL y ejecutar:

```sql
SELECT id, persona_id, punto_acceso_id, fecha, resultado, motivo
FROM logs_registroacceso
ORDER BY fecha DESC, id DESC
LIMIT 30;

SELECT p.username, t.cargo, t.terreno_id,
       EXISTS (SELECT 1 FROM properties_personavivienda pv
               WHERE pv.persona_id = p.id) AS tiene_vivienda
FROM properties_trabajadorterreno t
JOIN users_persona p ON p.id = t.persona_id
WHERE p.username = 'e.hidalgo';

SELECT 'personas demo' AS tabla, COUNT(*) AS cantidad
FROM users_persona WHERE email LIKE '%@demo.example.com'
UNION ALL
SELECT 'terrenos demo', COUNT(*) FROM properties_terreno WHERE nombre LIKE 'Terreno demo %'
UNION ALL
SELECT 'viviendas demo', COUNT(*) FROM properties_vivienda WHERE nombre LIKE 'Vivienda demo %'
UNION ALL
SELECT 'accesos demo', COUNT(*) FROM access_control_puntosacceso WHERE nombre LIKE 'Acceso demo %';
```

## Explicarlo durante la revisión

- **Semillas:** `get_or_create` busca los datos por identificadores demo estables.
  Solo crea lo que falta y la transacción revierte una carga fallida completa.
- **Operación:** el JWT identifica a `request.user`; la autorización relaciona
  esa persona con el punto exacto, su estado y su intervalo de vigencia.
- **Resultado:** HTTP 201 significa que el intento quedó guardado. El campo
  `resultado` expresa la decisión del negocio; un rechazo también tiene historial.
- **Permisos:** primero se limita el queryset a los registros propios y a los
  terrenos administrados. Después se aplican los filtros, que solo reducen datos.
- **Paginación:** `-fecha, -id` mantiene un orden definido incluso con fechas iguales.
  Cada respuesta contiene diez filas y el enlace a la siguiente página.

La colección y los tests automatizados quedan preparados en el repositorio.
La revisión visual y ejecución manual en Apidog se realizan con estos pasos.
