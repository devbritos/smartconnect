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
    Persona ||--o{ RegistroAcceso : intenta
    Persona ||--o{ RegistroAcceso : operador
    PuntosAcceso ||--o{ RegistroAcceso : registra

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
    }
```

Los maestros, vínculos y autorizaciones también heredan `created_at` y
`updated_at` de `BaseModel`. Un vínculo activo persona-vivienda es único por
pareja. Trabajos y autorizaciones exigen `fecha_fin > fecha_inicio`.
El registro guarda `operador_id = persona_id`, siempre obtenido del token;
la API no admite actuar en nombre de otra persona.

Las relaciones del intento usan `PROTECT`. La autorización se evalúa al operar
y el resultado queda guardado, aunque luego cambie su vigencia o se revoque.
