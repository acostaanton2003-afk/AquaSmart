# Fase 06: reportes y seguimiento demostrativo

## Ejecutar y presentar

Seguir instalación y dos terminales del [README](../README.md). Al actualizar esta rama,
instalar la nueva dependencia de imágenes desde la raíz:

~~~powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
~~~

No usar `--reload`, varios workers ni varias instancias durante la presentación: el estado
es temporal y pertenece a un único proceso. No se solicitan credenciales.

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
   y cambios de estado. Reiniciar FastAPI descarta todo el estado de sesión, incluida la evidencia.

## Límites y privacidad

- Solo modo `AQUASMART_DATA_SOURCE=local`, cliente loopback y Origin local permitido.
  No es autenticación para despliegue público. No cambiar a `0.0.0.0` para presentar desde otro equipo.
- Hasta 20 reportes por proceso, sin eliminación silenciosa. Al alcanzar el límite se rechaza
  la creación; reiniciar únicamente tras aceptar la pérdida del estado de sesión.
- JSON acotado a 3 000 000 bytes; imagen original hasta 2 MiB, JPEG/PNG comprobados por bytes,
  hasta 4096 px por lado y 8 millones de píxeles. La API reorienta, reduce a 1600 px y reconstruye
  JPEG sin EXIF; máximo almacenado 1 MiB por imagen, hasta 20 MiB de fotos en memoria.
- No se escriben archivos fotográficos, no se envían a Supabase/Storage y no entran a Git.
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

Las integraciones modifican **solo memoria local**, pueden crear un reporte sintético resuelto
y restablecen telemetría. Reiniciar FastAPI después de las pruebas si se quiere una sesión limpia.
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
