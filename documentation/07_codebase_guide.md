# Guía de comprensión del código de AquaSmart

Esta guía incorpora el cierre de validación PostgreSQL y carga sintética reportado por el usuario. Codex no se conectó independientemente a Supabase. Fase 03.1 añade localmente API protegida de monitoreo y conector PostgreSQL, sin ejecutar integración remota. El frontend no cambió y /health sigue sin consultar la base. Para instalación, versiones y comandos completos, consultar [README](../README.md). Para decisiones futuras, consultar [arquitectura](03_architecture.md); para resultados de ejecución, [registro de verificaciones](06_local_development.md). Mantener esta guía actualizada al finalizar cada fase.

## Estructura actual y responsabilidades

| Ubicación | Responsabilidad |
| --- | --- |
| AGENTS.md | Reglas permanentes, seguridad, fases y política de commits. |
| README.md | Introducción, instalación, ejecución, pruebas y acceso a la documentación. |
| .gitignore | Excluye secretos locales, entornos, dependencias, cachés y resultados de build. |
| .env.example | Plantilla pública de VITE_API_BASE_URL; nunca contiene credenciales de base. |
| backend/.env.example | Plantilla ficticia privada del servidor; copiar solo a backend/.env, ignorado. |
| documentation/10_monitoring_api.md | Contratos, configuración, pruebas locales y procedimiento manual pendiente de autorización. |
| documentation/01_project_scope.md | Alcance académico, MVP y riesgos. |
| documentation/02_requirements.md | Requisitos de negocio y aceptación, todavía pendientes de implementación. |
| documentation/03_architecture.md | Arquitectura y decisiones propuestas; distingue la base implementada del trabajo futuro. |
| documentation/04_development_roadmap.md | Etapas, dependencias y autorización para avanzar. |
| documentation/05_security_guidelines.md | Tratamiento de datos, secretos, entradas y acceso futuro. |
| documentation/06_local_development.md | Herramientas, dependencias, resultados y registro de las fases 01 y 01.1. |
| documentation/07_codebase_guide.md | Orientación para comprender y modificar la base de código actual. |
| documentation/08_database_design.md | Diccionario y decisiones del modelo, con ajustes SQL de fase 02.2. |
| documentation/09_supabase_setup.md | Registro canónico de evidencia manual del usuario, límites y procedimientos del ejecutor. |
| database/tools/build_supabase_runner.mjs | Generador local sin red: ensambla fuentes SQL y manifiesto con hashes. |
| database/tools/supabase-sql.mjs | Guardas y plantillas SQL del ejecutor remoto preparado. |
| database/tools/build_supabase_runner.test.mjs | 15 pruebas del generador; no ejecutan PostgreSQL. |
| database/supabase/002_preflight.sql | Consulta inicial de solo lectura, con autorización remota separada. |
| database/supabase/003_verify.sql | Consulta de tablas, datos, restricciones, triggers, RLS y permisos. |
| database/supabase/generated/ | Tres operaciones SQL bloqueadas y manifiesto ligados al destino; derivados ignorados por Git. |
| database/README.md | Orden de ejecución, comprensión del SQL, consultas y límites de validación. |
| database/migrations/001_create_schema.sql | Ocho tablas e índices, restricciones, RLS y permisos iniciales. |
| database/migrations/002_integrity_rules.sql | Triggers mínimos para validación entre filas e historia atómica. |
| database/seeds/001_demo_data.sql | Fixtures sintéticos, sin usuarios Auth ni fotos, repetibles por UUID fijo. |
| database/tests/001_integrity.sql | Fuente de las 60 comprobaciones de integridad ejecutadas por el usuario mediante el bundle Supabase; no se ejecutó este archivo psql directamente. |
| database/tests/002_seed_reproducibility.sql | Fuente de nueve comprobaciones de reproducibilidad, aprobadas según ejecución manual reportada. |
| database/supabase/001_auth_references.sql | Adaptador futuro manual de FK a Auth; no ejecutado. |
| backend/app/__init__.py | Define el paquete Python app; no contiene lógica de negocio. |
| backend/app/main.py | Entrada Uvicorn: crea FastAPI, limita CORS, monta monitoreo y conserva /health. |
| backend/app/config.py | Valida variables privadas, destino, rol dedicado, certificado y límites; sin conexión al importar. |
| backend/app/database.py | Contexto de conexión TLS verify-full, timeouts, transacción de lectura y errores saneados. |
| backend/app/repository.py | SELECT parametrizados y ámbito fijo de residencial sintética; ninguna escritura. |
| backend/app/service.py | Transforma filas en contratos, resumen, puntos para mapa y paginación; no detecta anomalías. |
| backend/app/schemas.py | Modelos Pydantic públicos con UUID, fechas, unidades y campos permitidos. |
| backend/app/routes.py | Bearer privado, dependencias, validación y rutas /monitoring; sin autenticación de usuarios todavía. |
| backend/tests/test_database.py | Configuración, TLS, parámetros y ciclo de conexión con dobles locales. |
| backend/tests/test_monitoring.py | Contratos, errores, token y parámetros HTTP con repositorio simulado, sin Supabase. |
| database/supabase/004_dashboard_reader.sql | Nuevo rol NOLOGIN y siete políticas SELECT, bloqueados hasta autorización. |
| backend/tests/test_health.py | Tres pruebas: respuesta de salud, origen local permitido y origen externo sin autorización CORS. |
| backend/pytest.ini | Indica carpeta de pruebas y ruta de importación local. |
| backend/requirements-dev.txt | Versiones fijadas de dependencias backend, incluidas las de pruebas. |
| frontend/index.html | Documento HTML en español con el contenedor root y referencia a src/main.tsx. |
| frontend/src/main.tsx | Punto de entrada React: importa estilos y monta App bajo StrictMode. |
| frontend/src/App.tsx | Pantalla inicial, estado de conexión, consulta al montar y botón de reintento. |
| frontend/src/api/health.ts | Cliente HTTP: construye la URL, consulta /health y valida respuesta HTTP y JSON. |
| frontend/src/styles.css | Identidad visual, distribución, estados, foco y adaptación a pantallas pequeñas. |
| frontend/src/App.test.tsx | Tres pruebas de UI con fetch simulado: conexión, fallo/reintento y respuesta inválida. |
| frontend/src/App.integration.test.tsx | Una prueba de App con fetch real contra el backend; ejecución explícita mediante VITE_LIVE_TEST=true. |
| frontend/package.json | Scripts, dependencias directas y rango de Node admitido. |
| frontend/package-lock.json | Resolución exacta de dependencias para npm ci; debe versionarse. |
| frontend/tsconfig.json | Comprobación TypeScript estricta para fuentes y configuración Vite. |
| frontend/vite.config.ts | Plugin React y configuración Vitest con jsdom y limpieza de mocks. |

Generados localmente y excluidos de Git: backend/.venv/, backend/.pytest_cache/, archivos __pycache__/, frontend/node_modules/, frontend/dist/ y frontend/.env.local. Existe database/ con scripts SQL; todavía no hay carpetas de IoT, ML, RA ni despliegue.

## Puntos de entrada y flujo actual

Uvicorn carga app.main:app desde backend/. El navegador carga index.html, después main.tsx y finalmente App. El cliente usa la URL pública VITE_API_BASE_URL leída por Vite; no hay credenciales.

```mermaid
flowchart LR
    HTML["index.html"] --> ENTRY["main.tsx"]
    ENTRY --> UI["App.tsx: estado de conexión"]
    UI --> CLIENT["api/health.ts: fetch"]
    ENV["VITE_API_BASE_URL"] --> CLIENT
    CLIENT -->|"GET /health"| API["FastAPI: app/main.py"]
    API -->|"HTTP 200 · status: ok"| CLIENT
    CLIENT -->|"Éxito o error"| UI
```

1. App inicia en checking y ejecuta checkHealth con AbortSignal.
2. El cliente consulta la URL base más /health. FastAPI responde JSON con status igual a ok mediante HealthResponse.
3. El cliente rechaza errores HTTP, JSON inválido o un estado distinto de ok. App muestra connected o unavailable; el texto visible está en español.
4. Tras cinco segundos se aborta la solicitud. Al desmontar o reintentar, el efecto cancela la consulta anterior y evita actualizar un componente inactivo.
5. El botón incrementa attempt, lo que repite el efecto. No existe sondeo automático: si el backend se detiene después de conectar, se detecta al volver a comprobar o recargar.

CORS permite GET y Authorization desde http://127.0.0.1:5173 y http://localhost:5173, sin credenciales. CORS regula el acceso de navegadores; no es autenticación. /health solo comprueba el proceso API, sin consultar base de datos ni servicios externos.

## Conceptos aplicados

- Separación de responsabilidades: presentación en App, HTTP en api/health.ts y estilos en CSS; backend independiente dentro de una única aplicación.
- React funcional: useState mantiene estado; useEffect coordina la solicitud y su limpieza. StrictMode puede repetir el efecto en desarrollo para detectar problemas de limpieza.
- TypeScript: unión de estados y validación del JSON recibido como unknown. El tipado no reemplaza validar datos externos.
- FastAPI y Pydantic: ruta HTTP y contrato de respuesta tipado. ASGI es la interfaz usada por Uvicorn para servir la aplicación.
- Programación asíncrona: fetch y promesas; AbortController cancela solicitudes pendientes.
- Pruebas por responsabilidad: TestClient para API, mocks para UI aislada y una consulta real para integración. jsdom representa el DOM, pero no sustituye un navegador real ni comprueba visualmente CSS o CORS.
- Clean Code y SOLID proporcionales: funciones pequeñas y responsabilidades claras, sin capas ni interfaces adicionales que esta base aún no necesita.

## Cómo ejecutar, comprender y modificar

Seguir primero la instalación y los dos comandos de inicio del [README](../README.md). Abrir http://127.0.0.1:5173 y consultar http://127.0.0.1:8000/health.

Para leer el código, recorrer index.html → main.tsx → App.tsx → api/health.ts → backend/app/main.py; después revisar las pruebas correspondientes. La configuración de la API vive en el backend; VITE_API_BASE_URL vive en frontend/.env.local y requiere reiniciar Vite si cambia. VITE_LIVE_TEST es una opción de pruebas, no una funcionalidad del producto.

Antes de editar, revisar Git y AGENTS.md. Cambiar textos/estructura en App, presentación en CSS, consulta HTTP en api/health.ts o contrato de salud en main.py. Si cambia un contrato, actualizar cliente y pruebas juntos. Ejecutar pruebas y build siguiendo README y registrar resultados reales. La fase 03.1 implementa el acceso de lectura localmente; toda operación remota sigue requiriendo autorización específica y comprobar el destino. Leer contratos y pasos en 10_monitoring_api.md antes de habilitar la conexión. Actualizar esta guía al cerrar cada fase y proponer el commit manual correspondiente.

## Revisión visual manual en navegador

Esta es una comprobación manual pendiente; no se presenta como ejecutada automáticamente.

1. Iniciar backend y frontend en dos terminales con los comandos del README. Abrir http://127.0.0.1:5173 en Chrome, Edge o Firefox.
2. Confirmar nombre AquaSmart, descripción, colores azul oscuro/celeste/blanco y aviso de infraestructura simulada. Verificar que el estado termina en Backend conectado.
3. Abrir herramientas de desarrollador (F12), pestaña Network/Red, y pulsar Comprobar conexión. Revisar GET http://127.0.0.1:8000/health, HTTP 200 y JSON con status: ok. Confirmar ausencia de errores de aplicación o CORS en Console/Consola.
4. Detener únicamente el backend con Ctrl+C en su terminal y pulsar Comprobar conexión. Debe aparecer Backend no disponible; el botón vuelve a habilitarse. El navegador puede registrar el error de red esperado.
5. Reiniciar el backend y volver a pulsar el botón. Debe recuperarse Backend conectado sin recargar la aplicación.
6. Usar Tab hasta el botón: confirmar foco visible y activación con Enter o espacio. Comprobar que el estado se entiende por texto, además del color.
7. En el modo adaptable de las herramientas del navegador, probar 360 px y luego escritorio: texto legible, sin desplazamiento horizontal y botón accesible. Esto no equivale a validación en un teléfono físico.
8. Registrar navegador, tamaño de pantalla y resultado observado; no marcar esta revisión como aprobada hasta realizarla. Al terminar, detener los servidores propios con Ctrl+C.

## Implementado y pendiente

Implementado: pantalla inicial adaptable, consulta/reintento de salud, API local con CORS restringido, pruebas y build reproducible.

SQL validado y datos persistidos según evidencia del usuario: [modelo relacional](08_database_design.md), [guía SQL](../database/README.md) y [registro de cierre](09_supabase_setup.md). Propone residentials → sectors → tanks → sensors → sensor_readings; incidents con incident_events y una foto privada opcional; alerts asociadas al sensor y, cuando corresponde, una lectura. auth.users se contempla como identidad externa futura. Un campo del tanque identifica su marcador RA. Este modelo no participa todavía en GET /health.

Preparado localmente: [ejecutor Supabase](09_supabase_setup.md). Node ensambla migraciones, pruebas y semillas en tres archivos SQL Editor. Las fuentes originales permanecen intactas y contienen las 69 comprobaciones. La envoltura remota requiere confirmar referencia/UUID/hashes, propietario, tablas vacías, RLS y permisos. Cada suite se revierte mediante su bloque EXCEPTION y devuelve un resultado visible; no crea RPC permanente. Solo tras un resultado real de 69 se permite la carga persistente opcional. El usuario completó manualmente migraciones, suites y carga persistente; los resultados están registrados en 09_supabase_setup.md. Codex solo verificó fuentes, inventarios, hashes y bloqueos localmente.

Pendiente: dashboard, series temporales, mapa real, reportes y fotografías funcionales, seguimiento, simulación IoT, alertas por reglas explicables, autenticación, validación real de la conexión de FastAPI y sus políticas de lectura, RA funcional prioritaria y despliegue. Infraestructura y sensores serán simulados. No existe modelo ML entrenado ni integración oficial con Aguas de San Pedro.


## Recorrido del backend de lectura (fase 03.1)

Leer routes.py → service.py → repository.py → database.py; config.py obtiene variables privadas y schemas.py define el JSON público. El diagrama de flujo, endpoints y pasos manuales están en [10_monitoring_api.md](10_monitoring_api.md). Una conexión por solicitud usa TLS y una instantánea de solo lectura; el resumen agrupa siete consultas y conserva null para sensores sin muestras. Los tests sustituyen repositorio/conector; no certifican PostgreSQL remoto. Para modificar un contrato, actualizar esquema, consulta, servicio y prueba correspondiente. Mantener secretos en backend/.env o variables del proceso; nunca en frontend.

## Preparación segura de credenciales (fase 03.2 en curso)

- backend/tools/set_reader_password.py: utilidad administrativa manual con getpass,
  destino Session Pooler exacto, TLS verify-full, marcador completo y guardas del rol.
  Genera SCRAM con libpq y protege/verifica registros dentro de una transacción.
  Mantiene NOLOGIN y no participa en las solicitudes FastAPI.
- backend/tests/test_set_reader_password.py: pruebas sin red con credenciales ficticias;
  verifica rechazo de guardas, fallo seguro de ajustes, TLS, errores saneados y NOLOGIN.

El usuario reportó la creación remota del rol y siete políticas con RLS en ocho tablas.
Codex no realizó una conexión independiente. La herramienta no fue ejecutada contra Supabase.
Para configuración, comando manual, seguridad y limitaciones, seguir la sección
«Herramienta local de contraseña» de [10_monitoring_api.md](10_monitoring_api.md).
No introducir contraseñas en SQL Editor. No hay cambios de migraciones, datos o dependencias.
El próximo trabajo funcional es establecer la contraseña tras autorización, habilitar LOGIN
por separado y verificar la conexión real de FastAPI; después corresponde el dashboard
cuando se autorice esa fase.

La herramienta administrativa incorpora --diagnose (solo consultas READ ONLY), --check-input
(prueba local con texto ficticio, sin conexión) y --show-asterisks (consola Windows y Python 3.13).
Los errores muestran etapa/categoría y nombres permitidos de ajustes o campos, sin errores
brutos del driver. La ruta CA puede ser relativa al directorio actual; no hay rutas personales
fijas. Procedimiento y límites en [10_monitoring_api.md](10_monitoring_api.md).

Las [reglas colaborativas de AGENTS.md](../AGENTS.md) y el
[roadmap](04_development_roadmap.md) exigen portabilidad, configuración reproducible,
ramas/PR y trabajo ordinario sin credenciales administrativas. El modo colaborativo con
datos simulados sigue pendiente; no confundir los dobles de pruebas existentes con ese modo.

La validación del rol informa discrepancias por atributo y configuración con valores
saneados. Conserva la exclusión de membresías del lector y solo admite la concesión
administrativa automática de PostgreSQL 17 a postgres (ADMIN sin INHERIT/SET).
La revisión y sus 133 pruebas específicas se registran en 10_monitoring_api.md;
esa diferencia de guardas es una explicación posible, aún sin confirmación remota.
