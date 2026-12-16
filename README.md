SmartConnect — API REST de control de acceso
Proyecto académico de la asignatura Back End, Ingeniería en Informática, INACAP.

Integrantes: Alan Rodriguez y Lukas Villagra
Docente: Javier Ahumada
Versión del proyecto: 1.0
1. Descripción
SmartConnect permite gestionar personas, terrenos, viviendas, puntos de acceso y autorizaciones de ingreso. La API valida accesos mediante credenciales RFID (UID), autenticación móvil con JWT e invitaciones temporales con código QR. Cada intento válido se registra en el historial con su resultado y motivo.

El proyecto simula la apertura de puertas y portones; no requiere dispositivos físicos ni una aplicación móvil para ejecutar las pruebas del backend.
2. Tecnologías y arquitectura
- Python 3.13 (entorno utilizado en AWS).
- Django y Django REST Framework.
- JWT para autenticación de usuarios.
- MariaDB en producción; utilizar una versión compatible con las dependencias de requirements.txt.
- AWS EC2 (Amazon Linux 2023), Gunicorn, Nginx y HTTPS.
- Postman o Apidog para consumir y probar la API.
Las solicitudes pasan desde las rutas de Django hacia las vistas o ViewSets. Los serializers validan los datos, la lógica de negocio comprueba permisos y condiciones de acceso, y el ORM persiste los resultados en la base de datos. config contiene la configuración del proyecto y access_control contiene componentes del control de acceso.
3. Instalación local
Requisitos
Instalar Git, Python, un servidor de base de datos compatible con la configuración del proyecto y un cliente de API. Si se utiliza MariaDB con mysqlclient, pueden ser necesarias las bibliotecas de desarrollo del conector y herramientas de compilación del sistema operativo.
Clonar el repositorio
Copiar la URL del repositorio desde GitHub (botón Code), reemplazar el marcador y ejecutar:
git clone <URL_DEL_REPOSITORIO>
cd <CARPETA_DEL_REPOSITORIO>
python -m venv venv
Activar el entorno virtual en Windows (PowerShell):
.\venv\Scripts\Activate.ps1
En Linux o macOS:
source venv/bin/activate
Instalar dependencias:
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
4. Configuración del entorno
Crear una base de datos local vacía y un usuario propio con permisos sobre ella. Copiar .env.example a .env:
# Windows
Copy-Item .env.example .env
# Linux / macOS
cp .env.example .env
Completar las variables de acuerdo con los nombres definidos en .env.example y config/settings.py. Se deben configurar la clave secreta de Django (DJANGO_SECRET_KEY), los hosts permitidos (DJANGO_ALLOWED_HOSTS), el modo DEBUG y los datos de conexión a la base de datos (nombre, usuario, contraseña, host y puerto). El puerto habitual de MariaDB es 3306.

Las semillas utilizan SMARTC_SEED_PASSWORD para las cuentas de prueba y SMARTC_SEED_READER_KEY para el lector simulado. Definir valores propios de prueba mediante el mecanismo de carga de entorno del proyecto.

No subir .env, contraseñas, JWT, claves del lector ni códigos QR activos al repositorio. Mantener .env.example con valores ilustrativos, nunca con secretos reales. En producción, configurar DEBUG=False y permitir únicamente los hosts necesarios.
5. Migraciones y datos iniciales
Ejecutar desde la carpeta que contiene manage.py, con el entorno virtual activo:
python manage.py check
python manage.py migrate
El proyecto utiliza un comando de gestión de Django para cargar datos de prueba reproducibles. Para localizar el nombre exacto del comando disponible en la versión clonada:
python manage.py help
Identificar el comando de semillas de SmartConnect y ejecutar (sustituyendo el marcador por su nombre real):
python manage.py <COMANDO_DE_SEMILLAS>
Ejecutarlo una segunda vez para verificar que no duplica registros. Las semillas del proyecto contemplan aproximadamente 100 registros por maestro, cuentas de prueba, invitaciones en diferentes estados e intentos de acceso para consultar el historial. No borrar registros ni reiniciar la base de datos de AWS para repetir las pruebas.

Iniciar el servidor local:
python manage.py runserver
Comprobar http://127.0.0.1:8000/api/info/.
6. Cuentas locales de prueba
Las contraseñas se definen localmente mediante SMARTC_SEED_PASSWORD antes de ejecutar las semillas; no se publican en este documento.
Usuario	Rol o escenario
seed_admin	Administrador del terreno principal
seed_admin_otro	Administrador de otros terrenos; aislamiento de permisos
seed_propietario_admin	Propietario administrador autorizado para emitir invitaciones
seed_propietario	Propietario
seed_arrendatario	Arrendatario
seed_conviviente	Conviviente
seed_trabajador	Trabajador autorizado sin vivienda asignada
seed_operador	Operador con permisos limitados de consulta
seed_sin_permiso	Usuario sin autorización de ingreso
Los siguientes identificadores corresponden al conjunto de semillas utilizado durante las pruebas en AWS. En una instalación nueva pueden variar: consultar las listas autorizadas y la salida del comando de semillas antes de usarlos.
Recurso	ID de referencia en AWS
Terreno principal / ajeno	93 / 94
Vivienda propia / vecina	93 / 94
Acceso permitido / denegado para propietario administrador	92 / 93
Acceso de otro terreno	101
Lector simulado	1
7. URLs de la API
Entorno	URL base
Local	http://127.0.0.1:8000
AWS	https://52.0.242.66
Endpoint público de información: /api/info/. En AWS se utiliza HTTPS; no desactivar la verificación del certificado.
Endpoints principales
Método	Ruta	Autenticación / función
GET	/api/info/	Pública; información del proyecto
POST	/api/token/	Pública; obtención de JWT
POST	/api/token/refresh/	Renovación mediante refresh token
GET, POST	/api/personas/	JWT; listado y creación según permisos
GET, PUT/PATCH, DELETE	/api/personas/{id}/	JWT; detalle, modificación y eliminación
GET, POST	/api/terrenos/	JWT; listado y creación
GET, PUT/PATCH, DELETE	/api/terrenos/{id}/	JWT; gestión según ámbito
GET, POST	/api/viviendas/	JWT; listado y creación
GET, PUT/PATCH, DELETE	/api/viviendas/{id}/	JWT; gestión según ámbito
GET, POST	/api/acceso/	JWT; puntos de acceso
GET, PUT/PATCH, DELETE	/api/acceso/{id}/	JWT; gestión de punto de acceso
POST	/api/viviendas/{id}/asignar-persona/	JWT; asignación autorizada
POST	/api/accesos/movil/	JWT; intento de acceso móvil
POST	/api/accesos/uid/	Credencial Device; intento RFID
POST	/api/invitaciones/	JWT; creación de invitación
GET	/api/invitaciones/{id}/	JWT; consulta autorizada
GET	/api/invitaciones/{id}/qr/	JWT; imagen SVG del QR
PATCH	/api/invitaciones/{id}/duracion/	JWT; administrador autorizado
PATCH	/api/terrenos/{id}/duracion-invitaciones/	JWT; duración predeterminada
POST	/api/invitaciones/{id}/revocar/	JWT; solicitante o administrador autorizado
POST	/api/accesos/invitacion/	Pública; canje del QR
GET	/api/historial/	JWT; listado según permisos
GET	/api/historial/{id}/	JWT; detalle del intento
8. Autenticación JWT y pruebas en Postman
Importar la colección de SmartConnect incluida en el repositorio. Crear o seleccionar un Environment local, configurar base_url, seed_password, lector_id, lector_clave y los identificadores de acceso. Los valores sensibles deben permanecer privados.

Enviar POST /api/token/ con Body JSON:
{
  "username": "seed_propietario_admin",
  "password": "{{seed_password}}"
}
La respuesta esperada es 200 con access y refresh. En rutas protegidas enviar Authorization: Bearer {{token_propietario_admin}}. Guardar el valor de access en esa variable, o utilizar el script Post-response de la colección. Si el JWT vence, volver a iniciar sesión o enviar POST /api/token/refresh/ con {"refresh":"{{refresh_propietario_admin}}"} y actualizar el access token.
9. Demostración principal: invitaciones QR
Ejecutar las peticiones en orden utilizando una invitación nueva. Los ejemplos utilizan los IDs de referencia de AWS; adaptar para la base local.
1. Iniciar sesión como seed_propietario_admin mediante POST /api/token/.
2. Crear la invitación con POST /api/invitaciones/, autenticación Bearer y el siguiente JSON:
   {"nombre_invitado":"Invitado de prueba","acceso":92}
   Esperar 201 y guardar id como invitacion_id y codigo_qr como variable privada. El servidor aplica la duración configurada para el terreno; el cliente no la impone.
3. Consultar GET /api/invitaciones/{{invitacion_id}}/ y mostrar la imagen con GET /api/invitaciones/{{invitacion_id}}/qr/, ambos con JWT del solicitante. La consulta no consume el QR. En Postman utilizar Preview o Visualizer para mostrar el SVG.
4. Enviar POST /api/accesos/invitacion/ con No Auth y una puerta distinta:
   {"codigo_qr":"{{codigo_qr}}","acceso":93}
   Esperar 201 con denegado; la invitación no debe consumirse.
5. Repetir el canje con el acceso autorizado:
   {"codigo_qr":"{{codigo_qr}}","acceso":92}
   Esperar 201 con permitido y estado utilizada.
6. Reenviar la misma solicitud: esperar 201 con denegado por reutilización.
7. Consultar GET /api/historial/?ordering=-fecha o GET /api/historial/{id}/ con el JWT autorizado para comprobar los intentos persistidos.
El invitado no necesita cuenta ni JWT. El código es una credencial temporal y debe tratarse como dato sensible. El canje permitido debe consumir la invitación y registrar el intento dentro de una misma transacción, evitando que dos solicitudes concurrentes obtengan acceso.
Validaciones adicionales
El administrador puede configurar la duración predeterminada (inicialmente 30 minutos) y ajustar una invitación vigente mediante los endpoints PATCH de duración, enviando {"duracion_minutos":90} o el valor de prueba correspondiente. El sistema debe conservar el código y la fecha de emisión al ajustar, registrar el cambio y rechazar ajustes sin permisos, valores inválidos o invitaciones no vigentes. Probar revocación, vencimiento, puerta incorrecta y dos canjes concurrentes de un QR nuevo. Para revocar utilizar el endpoint POST de revocación, sin body, con el JWT autorizado.
10. Otras pruebas de negocio
Medio	Caso permitido	Caso denegado
Móvil	seed_propietario_admin, acceso 92	Mismo usuario, acceso 93
UID	Credencial activa y trabajador autorizado	Credencial bloqueada
QR	Invitación vigente y puerta correcta	Segundo canje del mismo QR
Móvil: POST /api/accesos/movil/ con Bearer JWT y {"acceso":92}.

RFID: POST /api/accesos/uid/ con header Authorization: Device {{lector_id}}:{{lector_clave}} (sin Bearer) y {"uid":"SC-SEED-RFID-ACTIVA","acceso":92}. Para el caso bloqueado utilizar SC-SEED-RFID-BLOQUEADA.

Asignación: POST /api/viviendas/93/asignar-persona/ con JWT autorizado y {"persona":109,"rol":"CONVIVIENTE"}, siempre que el vínculo no exista previamente. Repetir para comprobar rechazo de duplicados; no eliminar vínculos ajenos para forzar la prueba.

Historial paginado: GET /api/historial/?page=1&page_size=10&ordering=fecha; cambiar a page=2 y ordering=-fecha para verificar paginación y orden descendente. Los permisos limitan los registros visibles antes de paginar.

En las seis pruebas principales registrar método, URL, datos enviados, respuesta y consulta del intento persistido. Ocultar datos sensibles en las capturas.
HTTP	Significado esperado
200	Consulta o autenticación correcta
201	Recurso o intento de acceso creado, incluso cuando el resultado es denegado
204	Eliminación exitosa
400	Solicitud inválida o regla de negocio incumplida
401	Autenticación ausente, inválida o vencida
403	Operación de gestión no autorizada
404	Recurso o ruta no disponible; puede ocultar recursos ajenos
11. Despliegue en AWS
La API está desplegada en EC2 con Nginx como proxy inverso hacia Gunicorn en 127.0.0.1:8000, y MariaDB como base de datos. Gunicorn se administra mediante el servicio systemd smartconnect.

Para actualizar un despliegue existente, revisar previamente la rama y los cambios locales, contar con respaldo de la base de datos y ejecutar las migraciones necesarias:
cd /home/ec2-user/smartconnect
source venv/bin/activate
git status
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check --deploy
sudo systemctl restart smartconnect
sudo nginx -t
sudo systemctl reload nginx
Verificar los servicios y la respuesta pública:
sudo systemctl status smartconnect nginx mariadb --no-pager
curl -i https://52.0.242.66/api/info/
Mantener HTTPS válido y renovado, DEBUG=False, variables secretas fuera de Git y la base de datos sin exposición pública. Verificar respuestas JSON 404 para recursos y rutas inexistentes. La renovación del certificado y la configuración final de DEBUG requieren comprobación en el servidor antes de la entrega.
12. Documentación y entrega
El repositorio debe incluir código fuente, requirements.txt, migraciones, .env.example, comando de semillas, este README, diagrama MER actualizado, modelo físico de MariaDB, informe técnico PDF y colección Postman o Apidog sin secretos ni QR activos.

El trabajo se organiza con ramas por tarea y Pull Requests revisados por los integrantes. Para identificar la versión entregada ejecutar git rev-parse HEAD y registrar el hash del commit junto a la URL del repositorio en el informe.
13. Alcance y consideraciones
La apertura física de puertas es simulada. Las cuentas de semillas se destinan únicamente a pruebas. No se contempla recuperación de contraseña como parte de la evaluación. Los IDs de prueba dependen de la base de datos; las invitaciones temporales pueden vencer o quedar consumidas entre ejecuciones, por lo que se recomienda crear una invitación nueva para cada demostración.
SmartConnect · INACAP · Back End · 2026