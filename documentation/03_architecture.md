# Arquitectura y decisiones
Estado: fase 01 implementa únicamente FastAPI /health, React/Vite, CORS local e integración. Fase 02.1 define el modelo y fase 02.2 agrega scripts SQL/fixtures/pruebas aún no ejecutados en PostgreSQL. Persistencia conectada y negocio pendientes.

## Flujo y módulos
Navegador React → API FastAPI → PostgreSQL de Supabase.
FastAPI organiza módulos de equipos, lecturas, incidencias, alertas y acceso, dentro de una aplicación. El simulador aporta lecturas sintéticas a través de servicios de dominio. El navegador obtiene los mosaicos del proveedor cartográfico; las fotos se guardan en Storage con permisos restrictivos.

React no recibe credenciales privilegiadas. FastAPI verifica identidad y autorización en cada escritura. La implementación decidirá acceso a datos con identidad de usuario y RLS; no usar una clave privilegiada para eludir permisos. Operaciones administrativas, si fueran necesarias, quedan en servidor y con autorización explícita.

## Modelo relacional diseñado en fase 02.1
El diccionario y diagrama de referencia están en [08_database_design.md](08_database_design.md). Se recomiendan residentials, sectors, tanks, sensors, sensor_readings, incidents, incident_events y alerts; auth.users es una dependencia futura de identidad.

El diseño refina el concepto inicial equipment en tanques/sensores concretos. La foto opcional se representa dentro de incidents en lugar de una tabla attachments; el marcador RA es un código único en tanks. Se conserva incident_events por el requisito de seguimiento con actor y hora. Consumo sigue siendo derivado del caudal de salida.

La autorización 02.1 no incluye SQL, configuración Supabase ni cambios en la API. Fase 02.2 materializa estas reglas en scripts dentro de database/: FK compuestas para coherencia, triggers mínimos e historial de incidencias atómico. Las pruebas reales de PostgreSQL y la integración quedan pendientes; ver database/README.md desde la raíz del repositorio.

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
