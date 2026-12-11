# Fase 06: reportes y seguimiento demostrativo

Guion actualizado para fase 08: los reportes confirmados ahora persisten en SQLite.
La evidencia de fases anteriores al final describe su estado histórico. Procedimiento
vigente de recuperación y pruebas: [almacenamiento local](14_local_incident_storage.md).

## Ejecutar y presentar

Seguir instalación y dos terminales del [README](../README.md). Al actualizar esta rama,
instalar la nueva dependencia de imágenes desde la raíz:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
~~~

No usar `--reload`, varios workers ni varias instancias durante la presentación: el estado
de telemetría es temporal y pertenece a un único proceso. Los reportes se guardan en SQLite.
No se solicitan credenciales.

1. Abrir http://127.0.0.1:5173. Confirmar modo demostrativo y niveles iniciales 15%, 65%, 65%.
2. Iniciar simulación, seleccionar posible fuga y aplicar escenario. En pocos ciclos
   aparecen caudal elevado y desequilibrio. Una alerta indica sospecha; no confirma una fuga.
3. Observar agua proporcional y caudales de las tarjetas e historial. Ir al mapa y filtrar
   advertencias. El fondo OSM requiere internet; la lista y ubicación por tanque siguen disponibles.
4. En una alerta pulsar **Reportar incidente**: conserva tanque, sector y ubicación.
   También se puede crear desde el mapa o el menú **Crear reporte**.
5. Completar título, descripción y categoría. Elegir ubicación pulsando el mapa o mediante
   el selector de tanque. No se solicita GPS. Adjuntar una imagen sintética JPEG/PNG opcional;
   comprobar vista previa, reemplazo y botón Quitar. En móvil el navegador puede ofrecer cámara.
6. Crear el reporte. Aparece en incidentes, indicador y mapa mediante polling de dos segundos.
   El detalle permite ver imagen, categoría, contexto de alerta e historial saneado.
7. Marcar En progreso y después Resuelto. El indicador disminuye y el marcador del incidente
   pasa a normal. Resolver un reporte **no cierra una alerta de sensor** ni elimina una anomalía.
8. Restablecer escenario: recupera telemetría y alertas originales; conserva reportes, fotos
   y cambios de estado. Reiniciar FastAPI actualizado recupera reportes/fotos/historial de SQLite;
   las lecturas y alertas generadas se descartan. Esto no recupera una sesión antigua solo en memoria.

## Límites y privacidad

- Solo modo `AQUASMART_DATA_SOURCE=local`, cliente loopback y Origin local permitido.
  No es autenticación para despliegue público. No cambiar a `0.0.0.0` para presentar desde otro equipo.
- Hasta 20 reportes persistentes, sin eliminación silenciosa. Al alcanzar el límite se
  rechaza la creación; reiniciar o resolver incidentes no libera capacidad.
- JSON acotado a 3 000 000 bytes; imagen original hasta 2 MiB, JPEG/PNG comprobados por bytes,
  hasta 4096 px por lado y 8 millones de píxeles. La API reorienta, reduce a 1600 px y reconstruye
  JPEG sin EXIF; máximo almacenado 1 MiB por imagen, hasta 20 MiB de fotos en SQLite y caché.
- Las fotos procesadas son BLOB dentro de SQLite, sin archivos fotográficos independientes;
  no se envían a Supabase/Storage y no entran a Git.
  El navegador conserva temporalmente la vista previa; las respuestas de detalle/foto usan no-store.
- No introducir personas, domicilios, placas ni ubicaciones reales. La ubicación debe estar
  cerca de la residencial sintética (±0.02 grados por eje). Fotos grandes de cámara deben reducirse
  antes de seleccionarlas; HEIC/SVG/GIF no se admiten. `capture` depende del navegador/dispositivo.
- Título 5–100 y descripción 10–1000 caracteres, categoría cerrada, relación sector/tanque
  validada. Los estados avanzan sin saltos: Abierto → En progreso → Resuelto. Se rechazan
  cambios basados en un estado obsoleto. No hay edición posterior ni reapertura en esta fase.
- Historial expone únicamente estado y fecha; nunca identidad de reportantes de la semilla.
- Ante un error de envío no se reintenta automáticamente: conservar borrador, actualizar y
  comprobar si se creó antes de reenviar. Un cambio de contexto del formulario descarta el borrador.

## Pruebas reproducibles

Desde la raíz, sin servicios remotos:

~~~powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider backend/tests
Set-Location frontend
npm.cmd test
npm.cmd run build
~~~

Para integración React/FastAPI, iniciar el backend local en otra terminal y, desde frontend:

~~~powershell
$env:VITE_API_BASE_URL = 'http://127.0.0.1:8000'
$env:VITE_LIVE_TEST = 'true'
npm.cmd test
Remove-Item Env:VITE_LIVE_TEST
~~~

Las integraciones deben usar **SQLite temporal e instancia aislada**, pues crean reportes
persistentes y restablecen telemetría. No ejecutarlas contra la sesión de presentación.
Los comandos de instancia aislada están en la guía de almacenamiento; los anteriores
requieren configurar primero ese backend y su VITE_API_BASE_URL.
Las pruebas normales omiten esas integraciones explícitamente. jsdom no comprueba composición CSS
ni carga visual de imágenes; la foto sí se descarga y decodifica en pruebas backend.

Revisión manual: tamaños 1440, 768, 390 y 360 px; comprobar menú/Escape, campos y botones
sin desbordamiento, tanque proporcional, teclado/foco, imagen y estado, mapa y fondo desconectado.
Activar reducción de movimiento: el agua cambia sin transición. Desconectar FastAPI y verificar
errores sin perder borrador; reiniciar y actualizar. No hay evidencia de revisión visual automática:
el runtime del navegador no pudo iniciar por un kernel ausente.

## Cierre de Git

Rama `feat/incident-reporting-demo`, creada desde main limpio, fase 05 integrada en 6ec7172.
Revisar pruebas, diff y ausencia de archivos privados antes del commit manual. Después publicar
rama, abrir PR, revisar, fusionar y actualizar main; no comenzar otra fase antes de integrar.
Se conserva el conector PostgreSQL bloqueado. Data API/Auth/RLS, RA y despliegue siguen pendientes;
Docker es una mejora futura opcional.

## Pulido visual 06.1

La fase 06 fue integrada mediante PR #2 (0fafa39) y el usuario confirmó manualmente el
flujo de incidentes. La rama `feat/demo-visual-polish` conserva esa funcionalidad:

- Incidentes recientes muestran miniaturas lazy cuando hay evidencia; pulsarlas abre
  el detalle. Sin evidencia o ante error se muestra una indicación discreta. La imagen
  existente se recorta con CSS: no se duplica el almacenamiento ni se añade un endpoint.
- Nivel y caudal se muestran con máximo un decimal, incluidos historial y tabla.
  La precisión de origen, cálculos, reglas y geometría del gráfico no cambia.
- Panel de simulación compacto, con controles principales visibles y reglas desplegables.
- Los iconos próximos del mapa se separan en píxeles con líneas hacia su ubicación.
  No son coordenadas nuevas; zoom y filtros recalculan la separación. Se reserva margen
  al encuadrar. La lista continúa disponible para seleccionar elementos.
- Formulario/seguimiento con espaciado interno y controles Seleccionar imagen / Usar
  cámara en español, accesibles por teclado. El diálogo del sistema y la cámara dependen
  del navegador; no se modifica su idioma ni se garantiza cámara en un equipo de escritorio.

Verificación ejecutada: 27 pruebas frontend aprobadas (24 unitarias y tres integraciones
con FastAPI local); TypeScript y build Vite correctos. No se repitió la suite backend:
no hay cambios Python y las integraciones verifican el flujo de la API existente.

El navegador integrado falló por kernel ausente. Como alternativa se ejecutó Edge headless
instalado, sin dependencias nuevas, con perfil temporal y capturas fuera del repositorio.
Se midió `scrollWidth <= clientWidth` a 1440, 768, 390 y 360 px y se verificó apertura/cierre
con Escape del menú móvil. Se detectó y corrigió desbordamiento del contenido del tanque
en tablet; la repetición no encontró desbordamiento de página ni excepciones de JavaScript.
Se revisaron capturas de escritorio, tablet, móvil, reportes, controles fotográficos y mapa.
El fondo OSM se bloqueó deliberadamente en esa revisión para comprobar la alternativa sin
cartografía; no certifica disponibilidad de internet ni la cámara de un dispositivo físico.

Antes de presentar, abrir al 100% de zoom y comprobar miniatura→detalle, un reporte sin
foto, vista previa/reemplazo/quitar, selector de cámara móvil y escenario de posible fuga.
Comprobar también el mapa con conexión normal. Mantener un único worker. Desde fase 08,
reiniciar conserva lo confirmado en SQLite, pero no las mediciones IoT. Los comandos de
arranque no cambian. Una sesión anterior en memoria no se migra automáticamente.
