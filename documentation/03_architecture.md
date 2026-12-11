# Arquitectura y decisiones

## Decisión vigente de fase 04.1

El monolito modular conserva React/TypeScript/Vite y FastAPI. El dashboard consume los
contratos de monitoreo mediante HTTP local; LocalMonitoringRepository obtiene sus filas
de la semilla SQL existente, adaptada a SQLite en memoria con la biblioteca estándar.
El servicio y los modelos Pydantic siguen separados del origen de datos. No se añade ORM,
base persistente local ni biblioteca de gráficos. La UI usa SVG y una tabla de muestras.

Solo AQUASMART_DATA_SOURCE=local habilita datos sintéticos sin autenticación. La fuente
remota permanece bloqueada. El conector PostgreSQL directo y su herramienta se conservan
como historial: el aprovisionamiento falló por permisos sobre log_statement según el usuario.
La siguiente fuente será Data API + Auth + RLS, sin credenciales administrativas en la
aplicación y con autorización específica antes de cualquier operación remota.
Docker sigue aplazado. El flujo y responsabilidades actuales están en
[07_codebase_guide.md](07_codebase_guide.md). Las propuestas anteriores de abajo se conservan
como historial y no sustituyen este orden de implementación.

## Estado anterior a 04.1

Estado: FastAPI /health y React/Vite conservan su comportamiento. La fase 03.1 implementa localmente conector PostgreSQL y API de monitoreo; integración real pendiente. Procedimiento y contratos en [10_monitoring_api.md](10_monitoring_api.md). Las migraciones, validación y carga demostrativa en Supabase fueron ejecutadas manualmente y reportadas por el usuario; Codex no obtuvo evidencia mediante conexión independiente. Registro en [09_supabase_setup.md](09_supabase_setup.md). Integración de persistencia y negocio pendientes.

## Flujo y módulos
Navegador React → API FastAPI → PostgreSQL de Supabase.
FastAPI organiza módulos de equipos, lecturas, incidencias, alertas y acceso, dentro de una aplicación. El simulador aporta lecturas sintéticas a través de servicios de dominio. El navegador obtiene los mosaicos del proveedor cartográfico; las fotos se guardan en Storage con permisos restrictivos.

React no recibe credenciales privilegiadas. FastAPI verifica identidad y autorización en cada escritura. La implementación decidirá acceso a datos con identidad de usuario y RLS; no usar una clave privilegiada para eludir permisos. Operaciones administrativas, si fueran necesarias, quedan en servidor y con autorización explícita.

## Modelo relacional diseñado en fase 02.1
El diccionario y diagrama de referencia están en [08_database_design.md](08_database_design.md). Se recomiendan residentials, sectors, tanks, sensors, sensor_readings, incidents, incident_events y alerts; auth.users es una dependencia futura de identidad.

El diseño refina el concepto inicial equipment en tanques/sensores concretos. La foto opcional se representa dentro de incidents en lugar de una tabla attachments; el marcador RA es un código único en tanks. Se conserva incident_events por el requisito de seguimiento con actor y hora. Consumo sigue siendo derivado del caudal de salida.

La autorización 02.1 no incluye SQL, configuración Supabase ni cambios en la API. Fase 02.2 materializa estas reglas en scripts dentro de database/: FK compuestas para coherencia, triggers mínimos e historial de incidencias atómico. La validación estructural y carga fueron reportadas por el usuario en el cierre 02.3.2. La integración de FastAPI, Auth, Storage, políticas de negocio y concurrencia sigue pendiente.

## Decisiones técnicas
| Tecnología | Decisión y criterio |
| --- | --- |
| React + TypeScript + Vite | Mantener para interfaz modular y validación estática; sin framework adicional. |
| FastAPI | Mantener por objetivo académico Python y reglas de dominio; un único backend. Si el plazo impide dos runtimes, evaluar React + Supabase como alternativa mediante decisión explícita, sin mantener dos backends equivalentes. |
| PostgreSQL / Supabase | Mantener para persistencia compartida; no configurar en fase 00. SQLite local es alternativa de contingencia, no almacenamiento durable en funciones efímeras. |
| Supabase Auth | Incorporar antes de permitir escritura pública persistente; lectura pública de datos sintéticos puede funcionar sin sesión. |
| Supabase Storage | Mantener al incorporar fotos, bucket privado y acceso autorizado; evitar pasar archivos grandes por funciones si se opta por carga firmada. |
| Leaflet + OpenStreetMap | Mantener; atribución visible y política de mosaicos obligatoria. No descargar masivamente ni asumir disponibilidad garantizada. |
| Apache ECharts | Mantener para series temporales; importar solo módulos necesarios y validar tamaño de carga. |
| AR.js + A-Frame | RA prioritaria según aprobación de fase 01. Validar un marcador y compatibilidad móvil; evaluar alternativas gratuitas si AR.js falla. Cargar en ruta separada; pendiente de implementación. |
| Scikit-learn | Excluir del MVP. Sin datos reales etiquetados no se justifica afirmar utilidad predictiva. Sustituir por reglas explicables. |
| Pytest + Vitest | Mantener para reglas, validación y comportamientos relevantes al existir código. |
| Docker | Posponer a fase 09; desarrollo inicial nativo en Windows, sin obligatoriedad de contenedores. |
| Vercel | Candidato para frontend estático. Backend Python requiere validar límites y compatibilidad de funciones, conexión PostgreSQL y despliegue. No asumir un servidor persistente gratuito. |

## Simulación y despliegue
Generar datos de forma determinista por semilla e instante, con escenarios explícitos. En servidor sin procesos persistentes, ejecutar por solicitud acotada; en demo local puede usarse un script. No iniciar bucles permanentes dentro de funciones web. Mantener el reloj de simulación separado de la antigüedad real de una lectura para probar desconexiones.

Frontend público HTTPS; API bajo HTTPS y CORS restringido. Confirmar estrategia de conexión/pool antes de usar PostgreSQL desde funciones. La demo local sigue disponible si el alojamiento gratuito no cubre la arquitectura. Un frontend con datos precargados debe anunciar que no tiene persistencia compartida.

## Registro de decisiones
- ADR-001: monolito modular; reduce operación y duplicación.
- ADR-002: simulación y reglas primero; coste reproducible y resultados explicables.
- ADR-003 (actualizada en fase 01): RA funcional prioritaria y aislada; evaluar alternativas gratuitas ante incompatibilidad. ML entrenado fuera del MVP; reglas explicables inicialmente.
- ADR-004: cero gasto como restricción; cualquier cambio de proveedor o coste exige revisión.
- ADR-005: escritura compartida autenticada; evitar abuso de una demo pública.
- ADR-006 (fase 02.1): ocho entidades de dominio, un marcador por tanque y una foto por incidencia; UUID, timestamptz y coordenadas convencionales. Sin PostGIS ni multitenencia avanzada. Diccionario, integridad y seguridad conceptual en 08_database_design.md.

## Fuentes oficiales y restricciones revisadas
Consulta: 10 de diciembre de 2026. Condiciones sujetas a cambio; verificar de nuevo al desplegar.
- [Supabase: facturación y cuotas](https://supabase.com/docs/guides/platform/billing-on-supabase). Los planes tienen cuotas; no asumir uso ilimitado.
- [Supabase: pausa de proyectos gratuitos](https://supabase.com/docs/guides/platform/free-project-pausing). La baja actividad puede provocar pausa; preparar la demo antes de la exposición.
- [Vercel: límites de funciones](https://vercel.com/docs/functions/limitations) y [runtime Python](https://vercel.com/docs/functions/runtimes/python). Validar duración, tamaño y ejecución por solicitud.
- [OpenStreetMap: política de mosaicos](https://operations.osmfoundation.org/policies/tiles/). Respetar atribución, caché y restricciones de uso.
- [AR.js: documentación](https://ar-js-org.github.io/AR.js-Docs/). Referencia para la futura prueba de compatibilidad; no se ha validado en dispositivos.



## Propuesta de siguiente fase: lectura desde FastAPI

**Registro histórico de la propuesta al cerrar 02.3.2.** La fase 03.1 autoriza e implementa el conector local y amplía el alcance a incidencias demo y datos de mapa, con acceso protegido. El rol y políticas aún no se aplican remotamente; ver 10_monitoring_api.md. La propuesta original era: un endpoint de lectura, por ejemplo GET /dashboard/summary, que recupere catálogo, últimas mediciones y alertas sintéticas desde Supabase. GET /health mantiene su significado de salud del proceso; no se convierte silenciosamente en una prueba de disponibilidad de base de datos.

- Acceso: rol PostgreSQL dedicado, por ejemplo aquasmart_dashboard_reader, con LOGIN y sin propiedad de tablas, privilegios administrativos ni BYPASSRLS. No usar postgres como identidad permanente ni claves API privilegiadas. Autorizar únicamente CONNECT, USAGE del esquema y SELECT de las tablas/columnas necesarias (catálogo, sensores, lecturas y alertas). Excluir incidencias privadas, eventos, fotos y auth en el primer flujo. Auditar permisos efectivos/heredados, incluidos los de PUBLIC.
- RLS: el rol nuevo necesitará políticas SELECT explícitas, limitadas a los datos sintéticos de la residencial demo. Con RLS habilitado, conceder SELECT sin política no hace visibles las filas. Mantener anon/authenticated restringidos y aquasmart fuera de Data API. Preparar una migración nueva y revisable al autorizarse; no editar las validadas. Referencia: [PostgreSQL RLS](https://www.postgresql.org/docs/current/ddl-rowsecurity.html).
- Cliente mínimo: evaluar Psycopg 3 con SQL explícito y parámetros separados de los valores, sin interpolar entradas. Fijar una versión estable compatible con Python 3.13/Windows durante la implementación. Para pocas consultas iniciales, usar contextos de conexión acotados, cierre garantizado y timeouts; añadir un pool pequeño solo si la evidencia lo requiere. No se instala nada en este cierre. [Instalación oficial](https://www.psycopg.org/psycopg3/docs/basic/install.html).
- Conexión: preferir el endpoint adecuado del diálogo Connect; evaluar pooler en modo sesión para Windows/red IPv4. Mantener TLS con validación del certificado y evitar complementos pagados. [Conexiones Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres).
- Configuración: variables de entorno privadas del servidor para host, puerto, base, usuario dedicado, contraseña y TLS. Cargar/validar explícitamente; el backend actual no carga .env. Versionar solo referencias necesarias en una plantilla, nunca secretos o cadenas reales; ningún secreto en VITE_. No pedir valores privados en chat.
- Separación mínima: app/config.py valida configuración; app/database.py gestiona la conexión; repositories/dashboard.py contiene SQL parametrizado; services/dashboard.py coordina agregaciones; schemas/dashboard.py define respuestas Pydantic; routes/dashboard.py valida parámetros y expone HTTP. Incorporar solo módulos que se utilicen, con dependencias explícitas/inyección simple, sin un framework adicional de abstracciones.
- Concurrencia del servidor: si se adopta un cliente síncrono, usar rutas/dependencias síncronas apropiadas; evitar llamadas bloqueantes dentro de async def. [FastAPI](https://fastapi.tiangolo.com/async/).
- Respuestas: consultas acotadas y paginación para históricos, unidades explícitas, origen SIMULADO y fecha de última lectura. Los fixtures históricos no se presentan como telemetría en vivo. No agregar escritura, simulador, Auth, Storage ni frontend de dashboard en este primer permiso.
- Pruebas: configuración inválida sin revelar secretos, repositorios parametrizados, servicio con repositorio falso, endpoint con dependencia de prueba y manejo de timeout/error. Después de autorización específica, integración de solo lectura con el rol dedicado, verificación de políticas/permisos y rechazo de escritura en un entorno de prueba autorizado. Las suites originales exigen tablas vacías y ausencia de políticas; no se fuerzan sobre la demo persistente ni se modifican para eludir esos requisitos.

Criterio de cierre propuesto: un GET recupera datos reales de PostgreSQL con el rol dedicado y conserva el etiquetado sintético; errores y pruebas son reproducibles, no hay cambios de datos ni permisos de escritura y /health continúa funcionando. Objetivo de costo cero usando herramientas gratuitas y el plan informado, sujeto a cuotas vigentes. Sin plazos, responsables o gastos inventados. La creación del rol, sus políticas, nuevas dependencias y cualquier operación remota requieren autorización en esa siguiente fase.
