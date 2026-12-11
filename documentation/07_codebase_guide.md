# Guía de comprensión del código de AquaSmart

Estado vigente: fase 04.1, modo local y dashboard responsive funcional. La API usa la
semilla original, React consume sus contratos y no se necesitan credenciales remotas.
Instalación, comandos y verificación visual: [README](../README.md).
Las decisiones y procedimientos remotos anteriores se conservan en
[10_monitoring_api.md](10_monitoring_api.md) y [09_supabase_setup.md](09_supabase_setup.md).

## Estructura y responsabilidades

| Ubicación | Responsabilidad |
| --- | --- |
| AGENTS.md | Reglas de seguridad, colaboración, autorizaciones y commits. |
| README.md | Instalación reproducible, configuración, ejecución y pruebas. |
| .env.example | URL pública de FastAPI para Vite; sin secretos. |
| backend/.env.example | Selección explícita de fuente y referencias históricas del conector. No se carga automáticamente. |
| backend/app/main.py | FastAPI, /health, CORS y exposición del header X-AquaSmart-Source. |
| backend/app/routes.py | Endpoints /monitoring, selección de fuente y denegación remota. |
| backend/app/demo_seed.py | Adaptación limitada de la semilla PostgreSQL a SQLite en memoria; tipado y verificación de 76 filas. |
| backend/app/local_repository.py | Proyección pública de lectura, últimas muestras, búsqueda y filtros/paginación de historial. |
| backend/app/service.py | Resumen y transformación de filas a modelos; conserva cálculos de fase 03.1. |
| backend/app/schemas.py | Contratos Pydantic, UUID, fechas, unidades y exclusión de datos privados. |
| backend/app/config.py, database.py, repository.py | Conector y consultas PostgreSQL históricos; no se invocan desde las rutas actuales. |
| backend/tools/set_reader_password.py | Herramienta administrativa conservada y bloqueada por permisos de Supabase; no habilitar LOGIN ni retirar protecciones. |
| backend/tests/test_local_monitoring.py | Integración real de semilla → repositorio → servicio → HTTP local; privacidad y bloqueo remoto. |
| backend/tests/test_monitoring.py | Contratos, errores, token histórico y validación con dobles. |
| backend/tests/test_database.py, test_health.py | Conector aislado con dobles y salud/CORS. |
| backend/tests/test_set_reader_password.py | Guardas administrativas y diagnósticos con conexiones simuladas. |
| database/seeds/001_demo_data.sql | Fuente única de los datos sintéticos: no duplicar sus valores en la UI o un JSON manual. |
| database/migrations/, database/tests/ | Modelo PostgreSQL y 69 comprobaciones originales, sin modificaciones en esta fase. |
| database/supabase/, database/tools/ | Scripts/ejecutor e historial de validación remota; conservar confirmaciones locales bloqueadas. |
| frontend/src/main.tsx | Entrada React en StrictMode e importación de estilos. |
| frontend/src/App.tsx | Navegación adaptable, carga de resumen, actualización, errores y aviso de demostración. |
| frontend/src/api/monitoring.ts | Tipos del cliente y fetch a FastAPI; verifica JSON básico y fuente local. |
| frontend/src/components/Dashboard.tsx | Indicadores, tarjetas de tanques, sensores, alertas e incidentes basados en la API. |
| frontend/src/components/HistoryChart.tsx | Selector de sensor, carga cancelable, gráfico SVG y tabla accesible de muestras. |
| frontend/src/components/Icon.tsx | Iconos SVG locales sin paquetes ni peticiones externas. |
| frontend/src/api/health.ts | Cliente de salud histórico, conservado; el dashboard consulta /monitoring. |
| frontend/src/styles.css | Paleta, composición, foco, estados y media queries de escritorio/tablet/teléfono. |
| frontend/src/App.test.tsx | Pruebas de UI con fetch simulado: datos, carga, errores, vacío, recuperación y navegación. |
| frontend/src/App.integration.test.tsx | React con fetch real a FastAPI cuando VITE_LIVE_TEST=true. |
| frontend/package.json, package-lock.json | Scripts y dependencias fijadas; no se añadieron paquetes. |
| documentation/04_development_roadmap.md | Orden vigente: 04.1 local, después Data API/Auth/RLS. |

## Flujo de la aplicación

~~~mermaid
flowchart LR
    UI["React: App y Dashboard"] -->|"GET /monitoring/overview"| API["FastAPI: routes"]
    API --> SERVICE["MonitoringService"]
    SERVICE --> REPO["LocalMonitoringRepository"]
    SEED["Semilla SQL versionada"] --> MEMORY["SQLite en memoria"]
    MEMORY --> REPO
    REPO -->|"Filas públicas"| SERVICE
    SERVICE -->|"Modelos Pydantic"| UI
    CHART["HistoryChart"] -->|"GET /monitoring/sensors/id/readings"| API
~~~

1. AQUASMART_DATA_SOURCE=local selecciona explícitamente datos públicos sintéticos.
   Sin esa selección, no se habilita la demo. Las fuentes remotas aún responden 503.
2. demo_seed lee el archivo mediante una ruta relativa al módulo, independiente del
   directorio donde se invoque Python. SQLite y las funciones auxiliares ejecutan únicamente
   las expresiones conocidas de esta semilla en memoria; no se crea una base en disco.
3. Los dos triggers locales reproducen el evento inicial determinista y la proyección
   de estado/fecha de las incidencias. No se emulan todas las restricciones PostgreSQL,
   RLS ni Auth. Las 69 pruebas SQL remotas anteriores son evidencia distinta.
4. Se comprueban los conteos: 1 residencial, 3 sectores, 3 tanques, 9 sensores,
   48 lecturas, 3 incidencias, 6 eventos y 3 alertas. La carga queda cacheada por proceso.
5. El repositorio proyecta solo campos de los contratos públicos y devuelve copias.
   incident_events no tiene proyección. Se excluyen autoría, metadatos de fotografías
   y alerts.evidence. Los 76 registros se reutilizan, pero solo 70 son legibles.
6. El servicio reutiliza los cálculos existentes: tres tanques, nueve sensores,
   ocho con muestras, dos incidencias no resueltas y tres alertas activas.
   No detecta anomalías nuevas ni usa el reloj del sistema para fingir desconexiones.
7. App carga el resumen con fetch y AbortController; los cambios de intento cancelan
   solicitudes anteriores. Actualizar no simula nuevos valores. Si falla, conserva el
   resumen previo con un aviso; en el primer intento muestra carga o error sin inventar métricas.
8. HistoryChart obtiene el historial seleccionado y ordena cronológicamente la serie para
   dibujarla. Usa % para nivel y L/min para caudal; no mezcla unidades. Un historial vacío
   conserva un mensaje explícito, sin sustituir muestras por cero.
9. La interfaz muestra origen demostrativo y horas de Honduras (UTC−6). Las lecturas son
   del 10 de diciembre de 2026. No se presentan como datos en vivo.

## Configuración y seguridad

Consultar los comandos exactos del README. El backend escucha en 127.0.0.1 y el frontend
en el puerto 5173. CORS permite los dos orígenes locales existentes y expone
X-AquaSmart-Source para que React verifique local. No se utiliza VITE_ para secretos.

La excepción de autenticación solo aplica al valor exacto local y al repositorio sintético.
data_api, postgres y valores desconocidos se bloquean; AQUASMART_DB_ENABLED no permite
activar lecturas remotas desde las rutas. /health comprueba solo el proceso.
En local, /monitoring/database-health significa disponibilidad de fixtures, no de Supabase.
El token histórico se conserva para pruebas de denegación, no constituye Auth remoto.

Los colaboradores no necesitan credenciales administrativas ni cuentas Supabase para
trabajar localmente. Seguir [AGENTS.md](../AGENTS.md): ramas independientes, Pull Requests,
lectura de guías antes de editar y preservación del trabajo ajeno. Los .env reales,
.venv, node_modules, __pycache__, .pytest_cache y dist permanecen ignorados por Git.

El usuario reportó conexión administrativa con TLS y validación de marcador/rol, pero
la herramienta se detuvo al intentar cambiar log_statement con SQLSTATE 42501.
No se recibió una comprobación remota independiente de Codex. El aprovisionamiento queda
bloqueado y su historial se conserva; no quitar protecciones ni habilitar LOGIN.
La siguiente integración utilizará Data API + Auth + RLS y requiere autorización específica.

## Cómo modificar y verificar

- Datos: editar la semilla solo en una fase autorizada y reiniciar FastAPI; si se amplía
  su sintaxis, adaptar el cargador y sus pruebas. El adaptador no es un intérprete general de PostgreSQL.
- Contratos: revisar schemas.py, servicio, repositorio, tipos de monitoring.ts y pruebas.
- Presentación: App coordina carga/navegación; Dashboard presenta secciones y HistoryChart el historial.
- Estilos: media queries a 1190, 980, 720 y 440 px. En móvil se oculta la barra lateral,
  se abre con botón/overlay/Escape y se apilan paneles; la tabla conserva scroll interno.
- Gráfico: SVG y tabla de valores sin biblioteca; no se implementa todavía zoom o exportación.

Pruebas realmente ejecutadas en 04.1: 199 backend aprobadas; frontend 10 unitarias y
una integración real con FastAPI aprobadas (11 en ejecución con VITE_LIVE_TEST=true);
compilación TypeScript/Vite correcta. Persiste una advertencia previa de Starlette/HTTPX.
La ejecución frontend normal omite explícitamente la integración si falta su variable.

La revisión visual no pudo ejecutarse: el navegador integrado terminó inesperadamente
en dos intentos y el runtime alternativo node_repl no encontró su kernel al iniciar,
incluso tras reiniciarlo. No hay evidencia visual de navegador ni validación en un teléfono
físico. La integración jsdom con fetch real no verifica CSS ni sustituye la revisión visual.
Seguir los pasos del README a 1440, 768, 390 y 360 px, incluyendo teclado, menú móvil,
unidades, ausencia de muestras, fallo del backend y recuperación.

## Funcionalidades implementadas y pendientes

Implementado: dashboard responsive local, indicadores, niveles por tanque, gráfico y
tabla de historial, estado configurado de sensores, alertas precalculadas, incidencias,
navegación, carga/error/vacío y actualización. Todo consume FastAPI y datos sintéticos.

Pendiente: Data API/Auth/RLS efectivos, conexión remota del dashboard, mapa real, reportes,
fotografías, simulador IoT en tiempo real, reglas de detección, RA funcional prioritaria
y despliegue. Docker permanece aplazado como mejora opcional. No se entrenó ML ni existe
integración oficial con Aguas de San Pedro. Esta fase no modifica datos o permisos remotos.
