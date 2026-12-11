# Diseño del modelo de datos — fase 02.1

## Estado y lectura educativa

Diseño aprobado en fase 02.1 y materializado en fase 02.2. La validación y carga posterior en Supabase fueron ejecutadas manualmente y reportadas por el usuario; Codex no se conectó independientemente. La evidencia vigente y sus límites están en [09_supabase_setup.md](09_supabase_setup.md). Las secciones de preparación/cierre de fases anteriores se conservan como historial. FastAPI sigue limitado a GET /health sin conexión PostgreSQL. Alcance y aceptación funcional en [alcance](01_project_scope.md) y [requisitos](02_requirements.md); arquitectura en [03_architecture.md](03_architecture.md); reglas generales de protección en [seguridad](05_security_guidelines.md).

Una tabla agrupa elementos de una misma clase. Una clave primaria (PK) identifica una fila; una clave foránea (FK) enlaza una fila existente de otra tabla. Una relación 1:N permite que un padre tenga varios hijos. Por ejemplo: una residencial contiene sectores; un sector contiene un tanque; el tanque tiene sensores; cada sensor acumula lecturas. Una incidencia es un reporte humano, mientras una alerta es una sospecha automática basada en reglas.

## Registro histórico de preparación en fase 02.2

Los scripts están en [database/README.md](../database/README.md), con orden, ejemplos SELECT/JOIN, semillas y pruebas. Durante aquella fase no se ejecutaron en PostgreSQL por falta de entorno local; el cierre manual posterior se documenta en 09_supabase_setup.md. Esta sección actualiza las decisiones del diseño 02.1; las verificaciones de cierre 02.1 más abajo se conservan como registro histórico.

- Se utiliza el esquema propio aquasmart y las ocho tablas aprobadas.
- incidents.source distingue user_report de demo_seed. Un reporte humano nuevo requiere reporter_id; los fixtures tienen autor/actor nulos y no crean identidades Auth.
- PostgreSQL general conserva UUID de identidad sin FK; el adaptador futuro separado agrega FK a auth.users con SET NULL. Esto prepara identidad, no valida usuarios ni autentica solicitudes en el esquema general.
- FK compuestas implementan tanque/sector y lectura/sensor. Requieren UNIQUE adicionales (id, sector_id) y (id, sensor_id), justificados para integridad.
- La configuración estructural de catálogo es inmutable desde su creación: sector/residencial, tanque/sector y sensor/tanque/tipo/rol. Es más conservador que permitir cambios hasta tener historia.
- Triggers mínimos validan nivel según sensor y compatibilidad de regla/sensor. Lecturas y eventos históricos no se editan ni eliminan; se admite anonimización de actor para futura eliminación Auth. Esta excepción exige restringir permisos en integración.
- INSERT de incidencia crea su evento inicial con id igual al de la incidencia (válido entre tablas distintas). INSERT de evento posterior bloquea la incidencia, valida secuencia y actualiza estado atómicamente. Un constraint trigger diferido rechaza un estado final sin historia coherente.
- RLS está escrito en las ocho tablas, sin políticas permisivas. Se revoca PUBLIC y no se conceden roles de aplicación. Son controles en los scripts, no controles desplegados o probados.
- Nuevos reportes humanos, claims, políticas de negocio, Storage, EXIF, bytes de fotos, motor de anomalías y consumo siguen sin implementar. Una ruta de archivo válida no implica un archivo real.
- Referencias de autor/actor no tienen predeterminado en SQL general; la futura capa autenticada deberá suministrarlas. No se inventan UUID de cuentas para semillas.

### Fixtures y validación pendiente
Cantidades previstas: 1 residencial, 3 sectores, 3 tanques, 9 sensores, 48 lecturas, 3 incidencias, 6 eventos y 3 alertas. La ampliación de un tanque a tres da contenido a los tres sectores pedidos, sin multitenencia. Los UUID y fechas son fijos; tres eventos iniciales se crean automáticamente. Datos/fotos personales excluidos; fotos nulas. Las alertas son fixtures precalculados, no resultados de un motor.

Se prepararon 60 comprobaciones de integridad y 9 de reproducibilidad, todas con guardas de base aislada y ROLLBACK. Al cierre histórico 02.2 la ejecución real era 0. El usuario confirmó después las 69 comprobaciones y carga persistente; concurrencia e identidades reales siguen pendientes. No se usó SQLite ni se instalaron herramientas globales. Ver [database/README.md](../database/README.md) para límites y comandos.


## Evaluación crítica y entidades recomendadas

| Entidad | Decisión | Justificación |
| --- | --- | --- |
| residentials | Mantener | Identifica la única residencial ficticia y el centro del mapa; no implica multitenencia. |
| sectors | Mantener | Agrupa equipos e incidencias para navegación del mapa; usar un sector inicial si basta. Sin polígonos. |
| tanks | Mantener | Capacidad, posición e identificación RA propias del tanque. |
| sensors | Mantener | Distingue nivel/caudal, ubicación y habilitación; un sensor mide una sola magnitud. |
| sensor_readings | Mantener | Historial de mediciones sintéticas independiente de la configuración del sensor. |
| incidents | Mantener | Ubicación y descripción de un reporte de usuario; una foto opcional privada. |
| alerts | Mantener | Historial de condiciones detectadas y evidencia explicable. |
| incident_events | Agregar | Necesaria para RF-07: actor, hora y transición de cada cambio de estado. |
| auth.users | Referencia externa futura | Supabase Auth administra identidades; no es una tabla nueva de la aplicación. |

No agregar profiles, roles, memberships, attachments, markers, equipment, unidades ni catálogos de estados en el MVP. Los códigos de estados son pocos y se validan con restricciones. Una foto por incidencia cabe en la misma fila. Un código de marcador en cada tanque evita otra entidad. Sensores de RA se identifican desde el tanque asociado y su lista de lecturas; no necesitan marcadores propios en este alcance. Si se exige RA sobre válvulas/bombas o más de una foto, revisar el modelo antes de ampliar.

## Diagrama entidad-relación

Todas las relaciones son propuestas. AUTH_USERS representa auth.users futuro. Las columnas del diagrama son una selección; el diccionario es la referencia completa.

```mermaid
erDiagram
    RESIDENTIALS ||--o{ SECTORS : contiene
    SECTORS ||--o{ TANKS : ubica
    TANKS ||--o{ SENSORS : equipa
    SENSORS ||--o{ SENSOR_READINGS : registra
    SECTORS ||--o{ INCIDENTS : localiza
    TANKS o|--o{ INCIDENTS : referencia_opcional
    AUTH_USERS o|--o{ INCIDENTS : reporta
    INCIDENTS ||--|{ INCIDENT_EVENTS : conserva
    AUTH_USERS o|--o{ INCIDENT_EVENTS : actua
    SENSORS ||--o{ ALERTS : origina
    SENSOR_READINGS o|--o{ ALERTS : evidencia_opcional

    RESIDENTIALS {
        uuid id PK
        text name
        numeric latitude
        numeric longitude
    }
    SECTORS {
        uuid id PK
        uuid residential_id FK
        text name
    }
    TANKS {
        uuid id PK
        uuid sector_id FK
        numeric capacity_m3
        text ar_marker_code UK
    }
    SENSORS {
        uuid id PK
        uuid tank_id FK
        text measurement_kind
        text status
    }
    SENSOR_READINGS {
        uuid id PK
        uuid sensor_id FK
        numeric value
        timestamptz measured_at
        timestamptz received_at
        text source
    }
    INCIDENTS {
        uuid id PK
        uuid sector_id FK
        uuid tank_id FK
        uuid reporter_id FK
        text status
        text photo_object_path UK
    }
    INCIDENT_EVENTS {
        uuid id PK
        uuid incident_id FK
        uuid actor_id FK
        integer sequence_number
        text from_status
        text to_status
    }
    ALERTS {
        uuid id PK
        uuid sensor_id FK
        uuid reading_id FK
        text rule_code
        text severity
        jsonb evidence
        timestamptz closed_at
    }
    AUTH_USERS {
        uuid id PK
    }
```

Una residencial/sector/tanque/sensor puede existir antes de tener hijos, por eso las colecciones admiten cero. Cada incidencia debe tener al menos un evento inicial; esta condición requiere una operación transaccional, no solo una FK. Las referencias a usuario son obligatorias al crear, pero pueden quedar nulas al eliminar una cuenta. Cada alerta corresponde a un sensor y, salvo desconexión, a una lectura concreta. Una lectura puede fundamentar más de una regla.

## Convenciones del diccionario

- Nombres técnicos en inglés. S = obligatorio (NOT NULL); N = opcional. Sin predeterminado = debe suministrarse; no equivale a cadena vacía.
- Todas las PK son id de tipo uuid, S, valor predeterminado gen_random_uuid(), únicas e inmutables. Generación prevista al insertar, no configurada ahora.
- Cada tabla tiene created_at de tipo timestamptz, S, predeterminado now(), asignado por servidor e inmutable. En lecturas es el momento de persistencia; no reemplaza measured_at ni received_at.
- Toda FK usa uuid; nunca acepta una referencia inexistente. PK y UNIQUE ya implican índice; no duplicarlos.
- Textos se recortan antes de insertar; las longitudes se cuentan sobre el texto recortado. Rechazar caracteres de control no necesarios, sin interpretar HTML.
- Campos numéricos rechazan NaN y valores no finitos, además de límites. No confiar únicamente en una comparación inferior, especialmente con numeric.
- Las validaciones listadas son requisitos futuros para base de datos/API, no controles ejecutados.
- Resto de columnas y predeterminados en cada tabla; cualquier columna no listada no forma parte del modelo.

### residentials

Propósito: ficha de la residencial ficticia. PK y created_at según convenciones.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| name | text | S | Ninguno | 1–100 caracteres; UNIQUE |
| latitude | numeric(9,6) | S | Ninguno | Finito; entre -90 y 90 |
| longitude | numeric(9,6) | S | Ninguno | Finito; entre -180 y 180 |

Centro ilustrativo del mapa, no límites de propiedad. El MVP usa una sola fila semilla; no se expone creación de residenciales. No agregar una restricción artificial que impida varias filas a futuro ni lógica de organizaciones, planes o membresías. Índices adicionales: ninguno.

### sectors

Propósito: sector identificable de la residencial. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| residential_id | uuid | S | Ninguno | FK residentials.id |
| name | text | S | Ninguno | 1–80 caracteres; UNIQUE con residential_id |
| latitude | numeric(9,6) | S | Ninguno | Finito; -90 a 90 |
| longitude | numeric(9,6) | S | Ninguno | Finito; -180 a 180 |

La posición es un punto de referencia, no un polígono. El índice UNIQUE (residential_id, name) sirve también para listar sectores por residencial; no agregar otro sobre residential_id.

### tanks

Propósito: tanque simulado y primer equipo identificable por RA. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| sector_id | uuid | S | Ninguno | FK sectors.id |
| name | text | S | Ninguno | 1–80 caracteres; UNIQUE con sector_id |
| capacity_m3 | numeric(10,3) | S | Ninguno | Finito y mayor que cero |
| latitude | numeric(9,6) | S | Ninguno | Finito; -90 a 90 |
| longitude | numeric(9,6) | S | Ninguno | Finito; -180 a 180 |
| ar_marker_code | text | N | NULL | UNIQUE global cuando exista; 1–64 caracteres; patrón letras minúsculas, dígitos y guiones |

El índice UNIQUE (sector_id, name) cubre la búsqueda por sector. UNIQUE de ar_marker_code permite resolver un marcador sin recorrer los tanques; varios tanques sin marcador son válidos. El tanque elegido para la demo RA debe tener un código asignado.

### sensors

Propósito: dispositivo simulado asociado a un tanque; nivel y caudal son sensores distintos. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| tank_id | uuid | S | Ninguno | FK tanks.id |
| name | text | S | Ninguno | 1–80 caracteres; UNIQUE con tank_id |
| measurement_kind | text | S | Ninguno | level o flow; inmutable cuando existan lecturas |
| flow_role | text | N | NULL | inlet u outlet si measurement_kind = flow; NULL para level |
| status | text | S | enabled | enabled o disabled |
| enabled_at | timestamptz | N | now() | No nulo si enabled; NULL si disabled |
| latitude | numeric(9,6) | S | Ninguno | Finito; -90 a 90 |
| longitude | numeric(9,6) | S | Ninguno | Finito; -180 a 180 |

UNIQUE (tank_id, name) permite listar sensores del tanque sin otro índice. UNIQUE (tank_id, flow_role) limita a un caudal de entrada y uno de salida por tanque; admite varios NULL de sensores level. flow_role identifica qué sensor usar para consumo y posible fuga, sin depender del nombre visible. Al habilitar/reiniciar monitoreo, actualizar enabled_at desde servidor. No almacenar online/offline como estado editable: es un resultado temporal calculado. La separación permite distinguir un dispositivo deshabilitado voluntariamente de uno desconectado.

### sensor_readings

Propósito: historial de una sola magnitud por sensor. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| sensor_id | uuid | S | Ninguno | FK sensors.id |
| value | numeric(12,3) | S | Ninguno | Finito, no negativo; si level, además menor o igual a 100 |
| measured_at | timestamptz | S | Ninguno | Instante medido, incluido el reloj del escenario sintético |
| received_at | timestamptz | S | now() | Instante real de recepción, fijado por servidor |
| source | text | S | simulated | Solo simulated en MVP |

UNIQUE (sensor_id, measured_at) evita duplicados y permite recorrer el historial por tiempo en ambos sentidos. La unidad no se repite: level implica %, flow implica L/min. El límite de nivel depende de otra fila: se validará en servicio y mediante una validación transaccional/trigger de base de datos al implementar, no mediante un CHECK que consulte sensors. Rechazar cambios de measurement_kind o flow_role una vez que tenga historia. No se permiten modificaciones ordinarias de lecturas, solo inserción del simulador autorizado.

No imponer measured_at <= received_at: son relojes distintos en escenarios reproducibles. El simulador solo admite fechas dentro del escenario autorizado; un cliente común no puede fijar received_at. Índice adicional (sensor_id, received_at) para última recepción/desconexión; está justificado porque el orden de recepción puede diferir del orden medido.

### incidents

Propósito: reporte creado mediante un flujo real autenticado, inicialmente con contenido de prueba. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| sector_id | uuid | S | Ninguno | FK sectors.id |
| tank_id | uuid | N | NULL | FK tanks.id; si existe, pertenece al mismo sector |
| reporter_id | uuid | N histórico | Usuario autenticado | FK auth.users.id; obligatorio al crear; NULL solo tras eliminación de cuenta |
| description | text | S | Ninguno | 10–1000 caracteres |
| latitude | numeric(9,6) | S | Ninguno | Finito; -90 a 90 |
| longitude | numeric(9,6) | S | Ninguno | Finito; -180 a 180 |
| status | text | S | open | open, in_progress o resolved |
| photo_object_path | text | N | NULL | UNIQUE si existe; ruta relativa generada por servidor, no URL |
| photo_mime_type | text | N | NULL | image/jpeg o image/png |
| photo_size_bytes | integer | N | NULL | 1 a 5242880 inclusive |
| updated_at | timestamptz | S | now() | Servidor; no menor que created_at |

Los tres campos photo_* son todos nulos o todos no nulos. Los bytes quedan en Storage privado, nunca en PostgreSQL ni en Git. La identidad de quien reportó también define la propiedad de su foto; no duplicar uploader_id para una foto única. Una incidencia sin tanque es válida: puede señalar un problema en otro punto del sector. Consistencia tanque/sector: servicio más validación transaccional/trigger prevista. No guardar residential_id, que se obtiene a través de sector.

Índices: (sector_id, status, created_at) para listado administrativo; (reporter_id, created_at) para reportes propios y permisos; índice simple tank_id para consulta por equipo y comprobaciones FK. El UNIQUE de photo_object_path permite resolver propiedad de la foto. No agregar índices geoespaciales sin consultas de proximidad reales.

### incident_events

Propósito: historial ordenado de creación y transiciones; no es un registro general de auditoría. PK y created_at comunes (created_at es la hora del evento).

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| incident_id | uuid | S | Ninguno | FK incidents.id |
| actor_id | uuid | N histórico | Usuario autenticado | FK auth.users.id; obligatorio al crear el evento |
| sequence_number | integer | S | Ninguno | Mayor que cero; UNIQUE con incident_id; calculado en transacción |
| from_status | text | N | Ninguno | NULL solo en evento inicial; luego open o in_progress |
| to_status | text | S | Ninguno | open, in_progress o resolved |

Evento 1: from_status NULL y to_status open. Luego solo open → in_progress → resolved, sin saltos ni reapertura en MVP. El estado anterior coincide con el último evento y incidents.status. Cambiar estado y agregar evento es una sola transacción con bloqueo de la incidencia; no calcular el número desde el navegador. Evitar duplicados concurrentes con UNIQUE (incident_id, sequence_number). Sin UPDATE/DELETE ordinarios de eventos. Índice adicional actor_id para comprobaciones de eliminación de cuentas; el UNIQUE compuesto ya cubre la consulta de historia.

### alerts

Propósito: condición detectada automáticamente, nunca una fuga confirmada. PK y created_at comunes.

| Campo | Tipo PostgreSQL | Oblig. | Predeterminado | Restricción/validación |
| --- | --- | --- | --- | --- |
| sensor_id | uuid | S | Ninguno | FK sensors.id |
| reading_id | uuid | N | NULL | FK sensor_readings.id; pertenece al mismo sensor |
| rule_code | text | S | Ninguno | low_level, possible_leak o sensor_offline |
| severity | text | S | warning | warning o critical; asignada por regla |
| message | text | S | Ninguno | 1–300 caracteres; generado por servidor |
| evidence | jsonb | S | Ninguno | Objeto pequeño, hasta 4096 bytes serializados UTF-8; esquema validado |
| opened_at | timestamptz | S | now() | Hora real de detección |
| closed_at | timestamptz | N | NULL | Si existe, mayor o igual a opened_at |
| source | text | S | simulated | Solo simulated en MVP |

reading_id es obligatorio en low_level y possible_leak; NULL en sensor_offline, que también puede ocurrir sin lecturas. Coincidencia lectura/sensor requiere servicio y validación transaccional/trigger prevista. closed_at NULL significa alerta activa; no duplicar status.

Índices: UNIQUE parcial (sensor_id, rule_code) solo para alertas con closed_at NULL, evitando duplicados activos incluso con solicitudes simultáneas; (sensor_id, opened_at) para historial; índice reading_id para comprobaciones FK. evidence conserva rule_version, umbrales y ventana de evaluación, valores observados y rango de tiempos medidos; para desconexión conserva last_received_at si existe y timeout_seconds. No almacenar claves relacionales solamente dentro de JSON ni datos personales. Cada regla define su esquema y versión en código; no agregar un motor configurable o tabla de reglas.

## Integridad, fechas y unidades

### Claves y normalización
UUID para todas las entidades: se alinean con Auth, permiten generar identificadores sin secuencias compartidas y simplifican ejemplos/API. Cuestan más espacio que bigint y no sustituyen autorización. bigint sería adecuado para millones de lecturas; con la ventana académica el ahorro no justifica mezclar estrategias. Usar UUID aleatorios de generación estándar; no exigir UUIDv7 ni extensiones adicionales.

Se busca tercera forma normal: cada fila describe una entidad; no se repite residencial en sensores, tanque en lecturas ni unidad derivada del tipo de sensor. Las relaciones se reconstruyen con joins. incidents.status es el estado actual, y los eventos describen hechos históricos; esa duplicación intencional facilita listados y exige la transacción descrita. evidence es una instantánea histórica de la regla, no un reemplazo de las relaciones normalizadas.

### Fechas
timestamptz representa instantes; API recibe/emite ISO 8601 con zona y rechaza fechas sin zona. Conexiones y respuestas trabajan en UTC; la interfaz presenta America/Tegucigalpa. PostgreSQL no conserva el nombre de la zona original en ese tipo. measured_at es tiempo del escenario; received_at/opened_at/created_at son tiempo real del servidor. No usar el reloj simulado para autoría humana o antigüedad de conexión.

No usar updated_at como valor automático mágico: now() solo inicializa la columna; la operación autorizada deberá actualizarla. No se diseñan borrados automáticos por tiempo todavía.

### Coordenadas
WGS84 en grados decimales: latitude primero en API, longitude segundo, con rangos explícitos. Leaflet recibe [latitud, longitud]; no intercambiar con formatos que usan [longitud, latitud]. numeric(9,6) basta para marcadores ilustrativos, sin afirmar precisión GPS real. Rechazar pares incompletos, NaN e infinitos.

Los límites mundiales no prueban que un punto esté en un sector. El MVP identifica sectores manualmente y no promete pertenencia espacial exacta. La UI inicia en San Pedro Sula; la API restringirá el escenario de demo a sus puntos sintéticos autorizados. Si se decide una caja geográfica de selección, acordarla y probarla antes de imponerla; no inventar límites municipales.

PostgreSQL convencional basta para almacenar puntos y filtrar por sector. PostGIS se descarta por ahora: no hay polígonos, rutas, distancias ni búsquedas de vecino cercano que lo justifiquen.

### Borrado y cambios históricos
FK entre entidades de dominio: ON DELETE RESTRICT; no eliminar en cascada tanques, sensores, lecturas o incidencias con historia. Preferir deshabilitar sensores. No mover tanques entre sectores o sensores entre tanques cuando haya historia; eso alteraría su interpretación. La limpieza de datos sintéticos será una operación explícita autorizada y transaccional, en orden de dependencias.

FK reporter_id y actor_id: ON DELETE SET NULL para poder retirar una cuenta sin destruir incidentes. Solo una eliminación de identidad puede dejar esos campos nulos; revocar escritura directa que permita anonimizar arbitrariamente. El proceso de eliminación debe tratar antes los objetos de Storage del usuario: borrar fotos o transferirlas mediante proceso autorizado y retirar referencias, según política de retención. No prometer que una FK limpia Storage.

## Reglas mínimas de negocio

| Tema | Regla propuesta |
| --- | --- |
| Capacidad | capacity_m3 > 0; no modelar geometría del tanque. |
| Nivel | 0–100%; volumen estimado = capacidad × porcentaje / 100, aproximación académica que supone proporcionalidad. No guardar ambos valores. |
| Caudal | L/min no negativo; no admite flujo inverso en MVP. |
| Consumo | Integrar caudal × segundos / 60 / 1000 para m³, por sensor y tiempo medido. No sumar entrada y salida como si ambas fueran consumo; elegir explícitamente el sensor de salida. |
| Huecos | Intervalo nominal 5 s; para demo, hueco mayor de 10 s invalida integración de ese tramo. Ordenar por measured_at, rechazar duplicados y no integrar intervalos negativos. Marcar total incompleto. |
| Estado del sensor | disabled no genera desconexión; enabled usa última received_at posterior a enabled_at o enabled_at si no recibió datos. Más de 30 s sin recepción implica desconexión. No actualizar una bandera offline en cada consulta. |
| Histórico | Insertar lecturas; no sobrescribirlas para mostrar el último valor. Reintento del mismo sensor/instante no crea otra fila. Reinicio reproducible requiere limpieza controlada o usar un rango temporal nuevo: no silenciar conflictos de valores diferentes. |
| Nivel crítico | Sensor level < 20% abre alerta critical; cerrar al llegar a 25% o más. |
| Posible fuga | Sensor flow con flow_role outlet > 15 L/min durante tres lecturas consecutivas separadas como máximo 10 s, en escenario explícito de demanda baja: warning, no fuga confirmada. El simulador suministrará contexto de escenario al evaluador; no inferir demanda baja de cualquier caudal. |
| Desconexión | sensor_offline genera warning; sin lectura asociada. Cerrar cuando vuelve una recepción válida o al deshabilitar, dejando motivo en evidencia mediante operación autorizada. |
| Duplicados | Solo una alerta activa por sensor/regla. Recuperación cierra esa fila; una condición posterior puede abrir otra. Deshabilitar cierra alertas activas del sensor conservando motivo. |
| Incidencias | open → in_progress → resolved; evento inicial y transiciones con actor y hora; resolución es acción humana. |
| Foto | Cero o una; JPEG/PNG, hasta 5 MiB (5242880 bytes); verificar contenido, retirar EXIF y generar ruta. El tipo guardado no prueba seguridad del archivo. |
| Origen | Lecturas y alertas son simulated. Incidencias son reportes realmente registrados por usuarios, inicialmente con descripciones/fotos/coordenadas sintéticas. No etiquetar automáticamente un reporte humano como lectura IoT. |
| RA | Código opaco como tank-demo-01 resuelve un tanque y sus sensores. El código no contiene identidad, permisos ni secretos; solo lectura autorizada/pública sanitizada. La asociación código → archivo patrón/asset se gestionará en código al implementar RA. |
| Marcadores | Código único no garantiza reconocimiento de cámara. Validar el marcador físico y la biblioteca en fase RA; ante incompatibilidad, evaluar alternativa gratuita preservando el identificador lógico. No es geolocalización ni prueba de autenticidad del equipo. |

Los umbrales son parámetros de demostración, no ingeniería hidráulica validada. Consumo se calcula para la ventana pedida; no almacenar totales históricos ni pronósticos por ahora. Guardar versión/umbrales en evidence permite explicar una alerta aunque cambien reglas después.

## Seguridad conceptual: Auth, RLS y fotografías

Nada de esta sección está configurado. No almacenar contraseñas, correos, nombres reales ni tokens en tablas de dominio. UUID de usuario sigue siendo un identificador personal y no debe exponerse públicamente.

### Roles y acceso
Una única residencial de demo. Roles de aplicación operator y simulator asignados por un administrador confiable; no son nuevos roles PostgreSQL ni se derivan de user_metadata editable. Un usuario que simplemente inicia sesión no recibe permisos de operador. El MVP exige operator para reportar o modificar incidencias, coherente con el alcance aprobado; abrir registro a residentes sería una ampliación explícita.

La credencial del simulador futuro permanece en servidor, con permisos limitados; no habilita edición de usuarios ni lectura de fotos. No almacenar cuentas, roles o listas de administradores reales en el repositorio. Si se usan claims de app_metadata, la asignación es administrativa y se verifica el token firmado; considerar que una revocación puede requerir renovar/invalidar sesiones. No usar service_role para operaciones normales ni confiar en CORS como autorización.

| Datos/operación | Visitante anónimo | Autenticado sin rol | operator | simulator |
| --- | --- | --- | --- | --- |
| Catálogo e indicadores sintéticos sanitizados | Solo proyección pública | Igual | Lectura completa del catálogo | Lectura necesaria para simular |
| Incidencias/eventos privados | Sin acceso directo | Sin acceso | Leer reportes de demo; crear con identidad propia y cambiar estado mediante operación controlada | Sin acceso |
| Fotos/rutas/autores | Sin acceso | Sin acceso | Según política de incidencia; acceso firmado tras autorización | Sin acceso |
| Insertar lecturas y generar/cerrar alertas | No | No | No mediante escritura directa | Operaciones acotadas de simulación/evaluación |
| Cambiar catálogo | No | No | Solo administración futura explícita; sin CRUD genérico público | No |
| Borrar historia o cambiar roles | No | No | No en flujo ordinario | No |

El rol operator representa el equipo de demo de la única residencial; no se promete aislamiento entre residenciales. Al ampliar a varios conjuntos residenciales habrá que añadir pertenencia y rediseñar permisos.

### Políticas futuras, sin SQL
- Activar RLS en las ocho tablas de aplicación antes de exponerlas. Sin política permisiva, denegar; probar cada operación y cada rol.
- Usar auth.uid() no nulo y rol confiable como condiciones; en INSERT verificar identidad del autor y valores iniciales con WITH CHECK; en UPDATE controlar tanto fila previa (USING) como fila resultante (WITH CHECK).
- RLS filtra filas, no limita por sí sola las columnas que puede cambiar un actor. Restringir privilegios de columnas y canalizar transiciones por una operación transaccional validada. No permitir cambiar reporter_id, eventos o referencias arbitrariamente mediante la API REST directa.
- FastAPI verificará identidad/rol y propagará el contexto del usuario a la capa de datos con RLS. Una conexión SQL privilegiada no adquiere auth.uid() automáticamente. Definir y probar propagación en la fase de integración; no usar una conexión que omita políticas como atajo.
- Escrituras de incidencias/eventos y validaciones entre tablas se resolverán en una operación transaccional autorizada con privilegios mínimos. Evaluar funciones con identidad del invocador y triggers al implementar. Si hace falta una función privilegiada, justificarla, fijar búsqueda de esquema y restringir ejecución; no diseñar ahora un bypass general.
- Público: solo campos seleccionados de catálogo, lecturas e indicadores sintéticos; para incidencias, resumen sanitizado sin description, coordenadas exactas, autor ni rutas/fotos. Puede mostrar sector y estado. Exponer esa proyección desde API, sin SELECT anónimo sobre tablas privadas.
- Si se crean vistas públicas, revisar que no eludan RLS y que su definición y privilegios solo expongan lo aprobado. No asumir que una vista oculta datos por tener un nombre público.
- Distinguir validaciones locales (NOT NULL, CHECK, UNIQUE, FK) de condiciones entre tablas: tipo de sensor/valor, tanque/sector y lectura/sensor requieren operación/trigger futuro. Pruebas de concurrencia para transiciones y alertas activas, no solo validación de formulario.

### Storage privado
Un bucket fijo de fotos de incidencias, privado. Ruta relativa generada: incidents/<incident_uuid>/<object_uuid>.jpg o .png. No usar nombre original, correo, coordenadas ni tokens en la ruta; no guardar URL firmada persistente. El UUID del objeto no requiere una tabla de aplicación.

Solo permitir cargar/leer/eliminar objetos tras verificar identidad, rol y relación con la incidencia. Para una carga inicial, crear primero la incidencia con foto nula, autorizar ruta bajo su id, validar archivo y después asociarlo; una carga fallida debe poder limpiarse. La actualización de una fila y la carga de Storage no son una única transacción: prever compensación y limpieza de objetos huérfanos.

La política de Storage se aplica sobre sus objetos y se coordina con incidents; no se concede acceso solo porque el prefijo parezca correcto o el usuario conozca un UUID. La app emitirá URLs firmadas de duración corta después de autorización. Una copia de una URL firmada puede funcionar durante su vigencia; nunca incluirla en la proyección pública ni en logs.

Las filas y sus FK no borran archivos automáticamente. Cambiar o eliminar foto exige limpieza coordinada. Retención de pruebas y tratamiento de datos reales deben acordarse antes de admitirlos; la demo usa fotos y posiciones sintéticas.

## Ejemplo relacionado completo

Todos los siguientes registros son ilustrativos; no son seeds ejecutados ni cuentas creadas. UUID didácticos válidos:
- R = 10000000-0000-4000-8000-000000000001
- S = 20000000-0000-4000-8000-000000000001
- T = 30000000-0000-4000-8000-000000000001
- L = 40000000-0000-4000-8000-000000000001
- F = 40000000-0000-4000-8000-000000000002
- O = 40000000-0000-4000-8000-000000000003
- M = 50000000-0000-4000-8000-000000000001
- I = 60000000-0000-4000-8000-000000000001
- A = 70000000-0000-4000-8000-000000000001
- E1 = 80000000-0000-4000-8000-000000000001
- E2 = 80000000-0000-4000-8000-000000000002
- U = 90000000-0000-4000-8000-000000000001 (identidad ficticia externa).

Tiempos de ejemplo en UTC; la mayoría de created_at omitidos en la tabla se generarían al insertar.

| Tabla | Registro ilustrativo |
| --- | --- |
| residentials | id R, name Residencial Demo Aqua, latitude 15.500000, longitude -88.030000 |
| sectors | id S, residential_id R, name Sector Norte, latitude 15.500100, longitude -88.030100 |
| tanks | id T, sector_id S, name Tanque Central, capacity_m3 50.000, latitude 15.500200, longitude -88.030200, ar_marker_code tank-demo-01 |
| sensors | id L, tank_id T, name Nivel 01, measurement_kind level, flow_role NULL, status enabled, enabled_at 2026-12-10T17:59:00Z, latitude 15.500200, longitude -88.030200 |
| sensors | id F, tank_id T, name Caudal de entrada, measurement_kind flow, flow_role inlet, status enabled, enabled_at 2026-12-10T17:59:00Z, latitude 15.500210, longitude -88.030210 |
| sensors | id O, tank_id T, name Caudal de salida, measurement_kind flow, flow_role outlet, status enabled, enabled_at 2026-12-10T17:59:00Z, latitude 15.500220, longitude -88.030220 |
| sensor_readings | id M, sensor_id L, value 18.500, measured_at 2026-12-10T18:00:00Z, received_at 2026-12-10T18:00:01Z, source simulated |
| incidents | id I, sector_id S, tank_id T, reporter_id U, description Humedad observada en la maqueta del tanque., latitude 15.500200, longitude -88.030200, status in_progress, photo_object_path NULL, photo_mime_type NULL, photo_size_bytes NULL, created_at 2026-12-10T18:01:00Z, updated_at 2026-12-10T18:02:00Z |
| incident_events | id E1, incident_id I, actor_id U, sequence_number 1, from_status NULL, to_status open, created_at 2026-12-10T18:01:00Z |
| incident_events | id E2, incident_id I, actor_id U, sequence_number 2, from_status open, to_status in_progress, created_at 2026-12-10T18:02:00Z |
| alerts | id A, sensor_id L, reading_id M, rule_code low_level, severity critical, message Nivel simulado por debajo de 20%., evidence {"rule_version":1,"threshold_percent":20,"recovery_percent":25,"observed_percent":18.5}, opened_at 2026-12-10T18:00:02Z, closed_at NULL, source simulated |

Para adjuntar una foto de prueba a I, la operación futura podría establecer photo_object_path = incidents/60000000-0000-4000-8000-000000000001/a0000000-0000-4000-8000-000000000001.jpg, photo_mime_type = image/jpeg y photo_size_bytes = 102400, después de validar/cargar un objeto privado. No existe ese objeto.

Lectura educativa: la medición M indica 18.5% de T, equivalente aproximado a 9.25 m³ bajo la hipótesis de proporcionalidad. La alerta A explica el nivel bajo; no confirma una fuga. La incidencia I es una observación humana distinta y su evento E2 explica por qué aparece en atención. Escanear tank-demo-01 permitiría consultar T y sus sensores. Ninguno de esos flujos está implementado todavía.

## Índices, volumen y alternativas descartadas

Los índices propuestos se enumeran por entidad; verificar planes de consulta y eliminar los que no aporten al implementar. PostgreSQL no crea automáticamente todos los índices de las columnas que referencian una FK. Aquí las FK se cubren con índices explícitos o el prefijo de un UNIQUE compuesto. No indexar cada estado ni crear índices JSON/geográficos por anticipación.

Con tres sensores a intervalos de cinco segundos se obtienen 51840 lecturas por 24 horas continuas. Es una estimación aritmética, no medición de rendimiento ni prueba de que una cuota gratuita alcance indefinidamente. Generar solo lo necesario para el escenario, limitar ventanas y paginar. Sin particiones, TimescaleDB, colas, data warehouse ni caché distribuida para este MVP.

Alternativas descartadas:
- Una tabla universal equipment y relaciones polimórficas: exige más indirección sin equipos heterogéneos implementados.
- Tabla de marcadores: un marcador por tanque basta; separar al admitir varios marcadores/versiones físicas.
- Tabla de adjuntos: innecesaria para una foto; separar al admitir colecciones u otros tipos.
- Copiar usuarios/contraseñas: Auth gestiona identidad y evita credenciales de aplicación.
- Guardar todo en JSON: debilita relaciones y validación; JSON se reserva a evidencia histórica acotada.
- Valor y unidad por cada lectura: la unidad depende del sensor y repetirla abre inconsistencias.
- Alertas sin evidencia o sin persistencia: no permitirían explicar historial ni deduplicar activas.
- Solo incidents.status sin eventos: incumple seguimiento con actor/hora.
- PostGIS y multitenencia: sin necesidad actual.
- Migraciones y configuración cloud en esta etapa: fuera del permiso de fase 02.1.

## Riesgos y plan de validación posterior

El diseño no garantiza por sí solo permisos, rendimiento, reconocimiento RA ni coherencia concurrente. Reglas entre tablas, roles de Auth, funciones transaccionales y Storage se deben concretar y probar en fases autorizadas. No prometer 3FN perfecta ni seguridad porque exista un diagrama.

Antes de implementar, convertir el diccionario en migraciones revisables y preparar casos: valores fuera de rango, NaN, FK inexistente, sensor de tipo incorrecto, cambio de tipo con historia, tanque de otro sector, lectura de otro sensor, duplicados, transiciones simultáneas, dos alertas activas de la misma regla, cuenta eliminada, acceso anónimo, intento de suplantación y foto huérfana. Probar lectura pública sanitizada y acceso privado por separado. El endpoint /health no cambiará automáticamente a una prueba de conexión de base de datos.

Fase 02.2 recomendada: autorizar por separado el alcance de migraciones/versionado y pruebas de integridad, decidir el mecanismo transaccional y planificar acceso con identidad. No asumir permiso para configurar Supabase, instalar herramientas o desarrollar endpoints hasta que esa fase lo especifique.

## Fuentes oficiales consultadas

Consultadas durante esta fase; no se eligió ni instaló versión de PostgreSQL.
- [PostgreSQL: restricciones](https://www.postgresql.org/docs/current/ddl-constraints.html): PK, FK, UNIQUE y límites de CHECK entre filas/tablas.
- [PostgreSQL: fechas y zonas](https://www.postgresql.org/docs/current/datatype-datetime.html): semántica de timestamptz.
- [Supabase: RLS](https://supabase.com/docs/guides/database/postgres/row-level-security): auth.uid(), políticas y metadatos de autorización.
- [Supabase: usuarios](https://supabase.com/docs/guides/auth/users): identidad administrada y riesgos de user_metadata.
- [Supabase: buckets privados](https://supabase.com/docs/guides/storage/buckets/fundamentals) y [control de archivos](https://supabase.com/docs/guides/storage/security/access-control): protección independiente de fotografías.

## Registro de cierre

Git inicial limpio; fase 01.1 registrada en d4dce8f. Esta fase agrega solo documentación y actualiza referencias; sin SQL, dependencias, servicios externos ni cambios en frontend/backend. Verificaciones documentales y estado final se informan al entregar; no se ejecutan pruebas de una base inexistente ni se atribuyen controles diseñados a funcionalidades reales.

### Verificaciones de esta entrega
- Estado inicial limpio y commit de fase 01.1 d4dce8f confirmado mediante Git.
- Ocho secciones de diccionario presentes; revisión de relaciones, campos, ejemplos y responsabilidades de validación.
- Bloques Markdown balanceados y enlaces locales válidos. Mermaid revisado como texto; no se ejecutó un renderizador.
- git diff --check sin errores; frontend/backend, dependencias, lockfiles y configuración sin diferencias.
- Revisión de nombres y patrones comunes de secretos en candidatos rastreados y nuevos: cero hallazgos; no es auditoría exhaustiva.
- .env.local, .venv, node_modules y dist continúan excluidos.
- No se ejecutaron pruebas de aplicación ni build en esta etapa documental. Los resultados de fases anteriores no se atribuyen a esta entrega.
- Git final: cinco archivos modificados (AGENTS.md, README.md, documentation/03_architecture.md, documentation/04_development_roadmap.md y documentation/07_codebase_guide.md) y este documento nuevo sin seguimiento.

### Commit recomendado
Registrar esta fase documental por separado en GitHub Desktop antes de avanzar; no se ejecutaron commits ni pushes. Incluir exclusivamente los seis archivos anteriores.

Summary:
```text
docs: design the AquaSmart relational data model
```

Description:
```text
Define el modelo relacional del MVP con diccionario de datos, relaciones y ejemplos ficticios.
Documenta reglas de integridad, marcadores de realidad aumentada y seguridad conceptual de Auth, RLS y fotografías.
Actualiza la arquitectura, la guía del código y la hoja de ruta de la fase 02.1.
No agrega migraciones, dependencias ni cambios funcionales.
```

Fase 02.1 completada en su alcance documental; fase 02.2 pendiente de autorización.
