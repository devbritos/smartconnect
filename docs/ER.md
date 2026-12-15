# Diagrama entidad-relación

`Persona` hereda de `AbstractUser`: la cuenta JWT y la persona son el mismo
registro, por lo que no se necesita otra relación cuenta-persona.

```mermaid
erDiagram
    Persona ||--o| Credencial : tiene
    Persona ||--o{ Terreno : administra
    Terreno ||--o{ Vivienda : contiene
    Persona ||--o{ PersonaVivienda : participa
    Vivienda ||--o{ PersonaVivienda : vincula
    Persona ||--o{ TrabajadorTerreno : trabaja
    Terreno ||--o{ TrabajadorTerreno : emplea
    Terreno ||--o{ PuntosAcceso : contiene
    Persona ||--o{ AutorizacionAcceso : recibe
    PuntosAcceso ||--o{ AutorizacionAcceso : autoriza
    Persona |o--o{ RegistroAcceso : intenta
    Persona |o--o{ RegistroAcceso : operador
    PuntosAcceso ||--o{ RegistroAcceso : registra
    Persona ||--o{ CredencialRFID : titular
    PuntosAcceso ||--o{ DispositivoLector : vincula
    Persona ||--o{ Invitacion : solicita
    PuntosAcceso ||--o{ Invitacion : recibe
    Invitacion |o--o{ RegistroAcceso : origina
    Persona |o--o{ RegistroAcceso : solicitante
    Terreno ||--o{ CambioDuracion : audita
    Invitacion |o--o{ CambioDuracion : ajusta
    Persona ||--o{ CambioDuracion : realiza

    Persona {
        bigint id PK
        string username UK
        string rut UK
        string email UK
        boolean is_active
    }
    Credencial {
        bigint id PK
        bigint persona_id FK,UK
        string tipo
        boolean estado
    }
    Terreno {
        bigint id PK
        bigint administrador_id FK
        string nombre
        string ubicacion
        boolean estado
        integer duracion_invitacion_minutos
    }
    Vivienda {
        bigint id PK
        bigint terreno_id FK
        string nombre
        string numero
        string tipo
        boolean estado
    }
    PersonaVivienda {
        bigint id PK
        bigint persona_id FK
        bigint vivienda_id FK
        string rol
        boolean estado
    }
    TrabajadorTerreno {
        bigint id PK
        bigint persona_id FK
        bigint terreno_id FK
        datetime fecha_inicio
        datetime fecha_fin
        string cargo
        boolean estado
    }
    PuntosAcceso {
        bigint id PK
        bigint terreno_id FK
        string nombre
        string tipo
        boolean estado
    }
    AutorizacionAcceso {
        bigint id PK
        bigint persona_id FK
        bigint punto_acceso_id FK
        datetime fecha_inicio
        datetime fecha_fin
        boolean estado
    }
    RegistroAcceso {
        bigint id PK
        bigint persona_id FK
        bigint punto_acceso_id FK
        bigint operador_id FK
        datetime fecha
        string resultado
        string motivo
        string medio
        bigint invitacion_id FK
        bigint solicitante_id FK
        string nombre_invitado
    }
    CredencialRFID {
        bigint id PK
        bigint persona_id FK
        string uid UK
        boolean estado
    }
    DispositivoLector {
        bigint id PK
        bigint acceso_id FK
        string nombre
        string clave_hash
        boolean estado
    }
    Invitacion {
        bigint id PK
        bigint solicitante_id FK
        bigint acceso_id FK
        string nombre_invitado
        string codigo_qr UK
        datetime emitida_en
        integer duracion_minutos
        datetime vence_en
        datetime utilizada_en
        datetime revocada_en
    }
    CambioDuracion {
        bigint id PK
        bigint terreno_id FK
        bigint invitacion_id FK
        bigint actor_id FK
        datetime fecha
        integer anterior
        integer nueva
    }
```

Los maestros, vínculos y autorizaciones también heredan `created_at` y
`updated_at` de `BaseModel`. Un vínculo activo persona-vivienda es único por
pareja. Trabajos y autorizaciones exigen `fecha_fin > fecha_inicio`.
Para móvil, `operador_id = persona_id` viene del JWT; para UID se identifica
al titular mediante su tarjeta y se autentica al lector por separado. Para QR
ambos pueden ser NULL: se guardan invitación, nombre del invitado y solicitante.
Los códigos desconocidos quedan sin persona identificada. El historial nunca
incluye códigos QR ni tokens. `Persona.creada_por_id` (FK nullable a Persona)
conserva el ámbito de las cuentas nuevas hasta asignarlas.

La duración del terreno y de la invitación está limitada por CHECK a 1–1440
minutos. `CambioDuracion` guarda actor, fecha, valor anterior y nuevo; NULL en
invitación significa cambio del predeterminado. El consumo de QR y su intento
usan una misma transacción con bloqueo de invitación y actualización condicional.

Las relaciones del intento usan `PROTECT`. La autorización se evalúa al operar
y el resultado queda guardado, aunque luego cambie su vigencia o se revoque.
