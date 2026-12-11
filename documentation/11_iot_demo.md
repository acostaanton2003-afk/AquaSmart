# Demo local de monitoreo, mapa y simulación IoT

Guía del simulador de fase 05. La fase 06 añade fotografías y seguimiento local; para el
guion completo del 12 de diciembre seguir [12_incident_demo.md](12_incident_demo.md).
No se conecta Supabase ni se implementa Auth remota o RA. Docker está aplazado.

## Arranque reproducible

Seguir primero la instalación del [README](../README.md). Después de actualizar esta fase,
ejecutar npm.cmd ci en frontend/: Leaflet 1.9.4 y sus tipos están fijados en el lockfile.
La fase 05 no añadió dependencias Python; la 06 requiere reinstalar requirements-dev.txt
por Pillow. No se necesitan cuentas o claves privadas.

Terminal 1, desde la raíz:

~~~powershell
$env:AQUASMART_DATA_SOURCE = 'local'
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1
~~~

Terminal 2, desde la raíz:

~~~powershell
Set-Location frontend
npm.cmd ci
npm.cmd run dev
~~~

Abrir http://127.0.0.1:5173. Conservar VITE_API_BASE_URL=http://127.0.0.1:8000 en
frontend/.env.local. Reiniciar servidores antiguos para cargar el nuevo backend.
No usar múltiples workers ni arrancar otro backend para la misma demostración: cada
proceso tiene su propia memoria. Restablecer recupera la telemetría original y conserva
reportes, fotos y estados. Desde fase 08, reiniciar recupera lo confirmado en SQLite y
descarta solo telemetría generada. Guion vigente de cinco minutos en
[15_academic_delivery.md](15_academic_delivery.md).

## Guion breve de presentación

1. Restablecer: mostrar las tres alertas históricas, el dashboard y el mapa. Explicar
   que son datos sintéticos y que no existe integración oficial con Aguas de San Pedro.
2. Elegir Normal e Iniciar simulación: los tanques parten del 65%; las alertas históricas
   se archivan solo en memoria y llegan muestras nuevas de los nueve sensores.
3. Elegir Nivel bajo y Aplicar escenario: el tanque 1 parte del 12%. Aparecen su alerta
   crítica y los marcadores rojos del sensor, tanque y sector al actualizarse la interfaz.
4. Elegir Posible fuga y Aplicar escenario: la salida del tanque 2 ronda 32 L/min frente a
   una entrada cercana a 12 L/min. La alerta de salida es inmediata y el desequilibrio
   persistente aparece tras tres ciclos. Seleccionar ese sensor en el gráfico y el mapa.
5. Elegir Sin comunicación y Aplicar escenario: deja de emitir el sensor de salida del
   tanque 3. Esperar aproximadamente 6–10 segundos para ver la alerta y el estado de
   comunicación; el resto de sensores sigue generando muestras.
6. Pausar: verificar que los ciclos dejan de avanzar. Restablecer: volver a los 76
   registros originales de telemetría conservando reportes y seguimiento de la sesión.
   Ninguna acción cambia las semillas ni una base remota.

Cambiar de escenario establece condiciones iniciales demostrativas; no representa un
cambio físico instantáneo en un tanque. Después del inicio, la variación de nivel se
calcula a partir del volumen neto: (entrada−salida) L/min × segundos/60/1000, dividido
por la capacidad m³ y multiplicado por 100. El nivel se acota a 0–100%; no se pretende
modelar toda la hidráulica. El escenario de posible fuga supone baja demanda.

## Reglas y origen de los datos

| Regla | Valor predeterminado | Comportamiento |
| --- | --- | --- |
| low_level | Nivel <20% | Crítica; se recupera desde 25% para evitar oscilaciones |
| possible_leak | Caudal de salida >18 L/min | Advertencia de consumo anómalo, no fuga confirmada |
| flow_imbalance | Salida−entrada >8 L/min durante 3 ciclos | Advertencia persistente; requiere verificación humana |
| sensor_offline | Ausencia de comunicación >=6 s | Advertencia; no se inventan muestras del sensor ausente |

El ciclo es de dos segundos. Los umbrales son decisiones de demostración, no valores
universales de ingeniería ni métricas de precisión. Las reglas no son un modelo de IA
entrenado y no confirman fugas. Se pueden configurar con variables del proceso:

~~~powershell
$env:AQUASMART_RULE_LOW_LEVEL_PERCENT = '20'
$env:AQUASMART_RULE_RECOVERY_LEVEL_PERCENT = '25'
$env:AQUASMART_RULE_OUTLET_THRESHOLD_LPM = '18'
$env:AQUASMART_RULE_IMBALANCE_THRESHOLD_LPM = '8'
$env:AQUASMART_RULE_IMBALANCE_TICKS = '3'
$env:AQUASMART_RULE_OFFLINE_SECONDS = '6'
~~~

Reiniciar FastAPI después de configurarlas. backend/.env.example solo documenta los
valores: el backend no carga .env automáticamente. Valores inválidos se rechazan.

Las lecturas y alertas incluyen origin=historical o simulation. Los campos anteriores
se conservan; source sigue siendo simulated. Sensor añade telemetry_status y MapPoint
añade status/description. El nuevo código flow_imbalance solo se usa en memoria; no se
modificó el enum/restricción del modelo PostgreSQL original ni sus migraciones.

Al iniciar se archivan las alertas históricas en la copia de memoria para distinguirlas
de la detección actual; no es una resolución real de incidentes. Las alertas generadas
se deduplican por sensor/regla mientras estén activas, se cierran al desaparecer la
condición y pueden reaparecer con otro ID en un episodio nuevo. El panel conserva un
historial colapsable de las archivadas. El gráfico prioriza muestras nuevas si existen,
con opción de incluir el historial original para evitar comprimir segundos frente a días.

## Motor y API locales

FastAPI crea un único worker asyncio durante su lifespan. Empezar varias veces el mismo
escenario activo es idempotente: no crea tareas ni lecturas adicionales. Los GET/polling
no generan muestras. Un RLock protege comandos, ciclos y snapshots. Al pausar se congela
el reloj observado del escenario para no generar falsas desconexiones durante la pausa.
Si un ciclo falla, el motor se pausa y la UI permite restablecerlo.

Memoria: máximo 120 lecturas por sensor (1080 para nueve sensores) y 100 alertas generadas,
más las tres históricas. Los datos antiguos se descartan; las referencias reading_id de
alertas pueden señalar muestras ya expulsadas. No se ofrecen evidencias privadas ni
escrituras sobre incidentes. Reset restaura la copia inicial desde la semilla inmutable.

| Ruta | Función |
| --- | --- |
| GET /monitoring/simulation | Estado, escenario, ciclos y reglas públicas |
| POST /monitoring/simulation | action=start/pause/reset y scenario=normal/low_level/leak/offline |
| GET /monitoring/overview | Dashboard con mediciones y alertas actuales |
| GET /monitoring/sensors/{id}/readings | Historial acotado, paginado y con origen |
| GET /monitoring/map | Coordenadas y estados normales, advertencias o críticos |

Los controles requieren AQUASMART_DATA_SOURCE=local, cliente loopback y, si se envía
Origin, uno de los dos orígenes locales permitidos. CORS permite POST/Content-Type para
estos controles. No es autenticación remota; no escuchar en 0.0.0.0 ni desplegar este
controlador en internet. Las fuentes remotas siguen bloqueadas incluso con el token antiguo.

## Mapa y alternativa sin internet

Leaflet se sirve con los archivos compilados, no desde un CDN. Se conserva la atribución
de OpenStreetMap. El fondo usa https://tile.openstreetmap.org/{z}/{x}/{y}.png con el caché
normal del navegador; no se implementan descargas masivas, precarga ni mapas offline.
[Leaflet](https://leafletjs.com/download), [política oficial de mosaicos](https://operations.osmfoundation.org/policies/tiles/).

Los puntos provienen de /monitoring/map: residencial, sectores, tanques, sensores e
incidentes. S/T/●/! y colores distinguen tipos y estados. Los tanques y sectores heredan
el estado de las alertas de sus sensores; las incidencias abiertas/en progreso muestran
advertencia. No confundir esos incidentes históricos con alertas nuevas del simulador.
Los popups usan textContent para no interpretar HTML de etiquetas/descripciones.

Filtrar por tipo/estado y seleccionar un marcador o una fila muestra sus datos. La lista
permite seleccionar sensores cercanos cuyos iconos se superponen. El polling actualiza
estados sin recrear el fondo cartográfico ni restablecer continuamente el zoom.

Los mosaicos externos no garantizan disponibilidad. Ante fallo, el fondo puede quedar
vacío, pero marcadores, zoom y lista siguen funcionando. Para evitar solicitudes de
mosaicos durante una demo sin internet, iniciar Vite con:

~~~powershell
# Desde frontend/, antes de npm.cmd run dev:
$env:VITE_MAP_TILES_ENABLED = 'false'
npm.cmd run dev
~~~

Es una vista de coordenadas con marcadores, no un mapa de calles offline. Las ubicaciones
son demostrativas. No se usan claves privadas o servicios de pago.

## Verificación y pendientes

Backend: 212 pruebas aprobadas, incluyendo reloj controlado, reglas, deduplicación,
pausa/reset, límites, guardas y flujo escenario → API → mapa. Frontend: 15 pruebas
unitarias y dos integraciones con FastAPI real aprobadas (17 total). Una prueba usa
Leaflet real en jsdom, provoca tileerror y comprueba marcadores/atribución y popups sin
HTML interpretado. Las integraciones no descargan mosaicos: el renderer se prueba aparte.
TypeScript/Vite compila correctamente. Persiste la advertencia previa Starlette/HTTPX.

Comandos desde la raíz, con backend local activo para integración:

~~~powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider backend/tests
Set-Location frontend
$env:VITE_LIVE_TEST = 'true'
npm.cmd test
Remove-Item Env:VITE_LIVE_TEST
npm.cmd run build
~~~

Para la revisión visual final, ejecutar el guion a 1440, 768, 390 y 360 px, comprobar
menú, filtros, marcador/lista, error de mosaicos, selector de sensor y recuperación.
Las pruebas DOM no sustituyen un navegador ni confirman la disponibilidad de OSM en el
lugar de presentación. Preparar la alternativa sin fondo antes de la demo.

La inspección visual automatizada quedó bloqueada: dos intentos de iniciar el navegador
integrado fallaron (terminación inesperada y kernel ausente). No se presenta una captura
o una comprobación visual física como realizada.
