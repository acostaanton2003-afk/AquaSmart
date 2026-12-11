# Persistencia local de incidentes — fase 08

## Qué se conserva

SQLite estándar de Python guarda en `.aquasmart/incidents.sqlite3`:

- Reportes creados localmente: título, descripción, categoría, sector/tanque, ubicación,
  fechas, identificador y mensaje de la alerta relacionada, aunque la alerta deje de existir.
- Fotografías JPEG procesadas como BLOB: mismo saneamiento, límites y endpoint de miniatura/detalle.
- Eventos nuevos de estado: Abierto → En progreso → Resuelto. Se conserva también el avance
  realizado sobre un incidente original, sin copiar sus datos de semilla a la base.

Las 76 filas originales se cargan de la semilla como antes; no se insertan en SQLite
persistente. Las tres incidencias originales se combinan con los reportes nuevos y sus
eventos guardados. No se duplican al reiniciar. Las 48 lecturas originales y las alertas
históricas vienen de la semilla; lecturas y alertas generadas por IoT son solo memoria.
Restablecer sigue recuperando telemetría original y conservando los reportes/estados.

El diseño de fase 07.1 no cambia. La API añade `incident_storage: "sqlite"` al resumen;
el frontend muestra “Guardado local” únicamente cuando recibe esa confirmación. Si recibe
el contrato anterior sin esa capacidad, avisa que es una sesión anterior en memoria.

**No hay migración automática ni promesa de recuperación de reportes anteriores solo en
memoria.** No cerrar la sesión activa para probar esta fase. Conservar manualmente lo
necesario antes de autorizar su cierre. HMR puede actualizar los textos del frontend sin
haber reiniciado el backend: por eso la interfaz comprueba la capacidad explícita.

## Almacenamiento y errores

`incident_storage.py` concentra SQLite y el formato local versión 1 (`PRAGMA user_version`).
Dos tablas: `reports` contiene JSON del contrato tipado y el BLOB; `events` contiene ID,
secuencia, estado y fecha. Los seis eventos privados originales no se copian ni exponen.
El historial público sigue limitado a estado y fecha. Sin SQL dinámico a partir de entradas:
los valores usan parámetros. No se modifican migraciones PostgreSQL.

Una transacción `BEGIN IMMEDIATE` guarda reporte, foto y evento inicial; otra agrega cada
cambio de estado. Solo después de COMMIT se actualiza la caché bajo el RLock existente.
SQLite verifica el límite y el estado esperado dentro de la transacción. No se publica
éxito antes de confirmar ni se reintentan escrituras automáticamente.

La caché se carga al arrancar y solo se actualiza con escrituras confirmadas de esa instancia.
Usar **un worker y un backend por base**; compartir el archivo entre procesos no sincroniza
sus cachés. No editar ni mover el archivo mientras la aplicación esté abierta. La ruta no
se recibe desde HTTP y las escrituras conservan modo local, loopback y Origin permitido.

Se utiliza journal estándar DELETE, sincronización FULL y espera de bloqueo de dos segundos.
Las conexiones/transacciones se cierran por operación. Reporte, foto y evento no se separan
en archivos: no hay fotografías huérfanas. La base, journals y otros auxiliares están
ignorados en Git. SQLite no cifra el contenido: usar únicamente datos sintéticos.

Ante bloqueo, permisos, fallo de disco o escritura fallida se devuelve 503 saneado; no se
actualiza la caché ni se sustituye la base por memoria u otro archivo. Se conserva el último
estado confirmado. Una base corrupta, con versión desconocida o datos ilegibles impide
iniciar el modo local. Si el archivo desaparece después de iniciar, una operación de
almacenamiento falla en vez de crearlo de nuevo. No se intenta reparar automáticamente.
Eliminar la base con la aplicación cerrada pierde sus datos; un siguiente arranque crea
un almacén nuevo, no recupera el anterior.

Límites conservados: 20 reportes en total, JPEG/PNG original ≤2 MiB, 4096 px por lado y 8 MP;
JPEG procesado ≤1 MiB y 1600 px. Resolver, restablecer o reiniciar no libera el límite de 20.
No se añadió borrado, archivado automático o sincronización remota. Al alcanzar el límite,
detenerse y conservar una copia cerrada antes de decidir cómo preparar otra demostración.

## Ejecución y respaldo

Los archivos Instalar-AquaSmart.bat e Iniciar-AquaSmart.bat funcionan sin cambios de uso.
No se requieren paquetes adicionales ni credenciales. El instalador no elimina `.aquasmart`.
DETENER conserva lo confirmado y descarta telemetría temporal; no cerrar en mitad de un envío.

Para respaldar: cerrar **esa instancia** mediante DETENER, comprobar que terminó y copiar
`incidents.sqlite3` a una ubicación privada fuera de Git. No copiar una base abierta con
journals activos mediante el explorador. Para restaurar, conservar primero la base actual
y colocar la copia en la misma ruta con el backend cerrado. No mezclar archivos de dos bases
ni publicar respaldos, fotografías o journals en GitHub.

Predeterminado: ruta relativa al proyecto, independiente del directorio de la terminal.
Para pruebas se permite `AQUASMART_LOCAL_DATA_DIR`, que selecciona el directorio de datos
de una instancia. Usar una carpeta `.aquasmart` temporal exclusiva; no usarlo como fallback
para esconder un fallo de la base real. El archivo siempre se llama `incidents.sqlite3`.

## Pruebas sin cerrar la sesión activa

Toda la suite backend usa un `tmp_path/.aquasmart` diferente por prueba mediante conftest.
No reutiliza ni toca la base real. Incluye procesos Uvicorn en un puerto efímero: crear
reporte y foto desde una alerta generada, avanzar estados, cerrar y arrancar dos veces,
comparar bytes/ubicación/historial/referencia, verificar semillas sin duplicados y reset.
Además prueba transacciones abortadas, bloqueo, corrupción, versión incompatible y ruta
inválida, sin convertir errores en éxito o sobrescribir datos silenciosamente.

Desde la raíz:

~~~powershell
.\backend\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider backend/tests
~~~

Para integraciones frontend, terminal independiente desde la raíz (puerto 8018 libre):

~~~powershell
$taskDataRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('AquaSmart-prueba-' + [guid]::NewGuid())
$env:AQUASMART_LOCAL_DATA_DIR = Join-Path $taskDataRoot '.aquasmart'
$env:AQUASMART_DATA_SOURCE = 'local'
.\backend\.venv\Scripts\python.exe -B -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018 --workers 1 --no-access-log
~~~

En otra terminal, desde la raíz:

~~~powershell
Set-Location frontend
$env:VITE_API_BASE_URL = 'http://127.0.0.1:8018'
$env:VITE_LIVE_TEST = 'true'
npm.cmd test
npm.cmd run build
Remove-Item Env:VITE_LIVE_TEST
Remove-Item Env:VITE_API_BASE_URL
~~~

Detener con Ctrl+C **solo la instancia de prueba 8018**, conservando la misma variable de
directorio para volver a iniciarla si se desea revisar la recuperación. Los tests crean
reportes persistentes: no apuntarlos al backend de la presentación. Un build destinado
al uso habitual debe realizarse con la URL local habitual; el instalador ya la fija.
Las integraciones usan fetch real desde Node/jsdom sin Origin; no es una configuración
para servir un frontend alternativo en otro puerto. El navegador habitual conserva 5173/8000.

Validación manual después de autorizar la transición al backend actualizado: confirmar
“Guardado local”, crear un reporte sintético con foto, anotar ubicación y alerta, avanzar
a En progreso, usar DETENER y abrir de nuevo Iniciar-AquaSmart.bat. Comprobar foto, miniatura,
estado y eventos; resolver y repetir. Confirmar tres incidentes semilla más los creados,
sin duplicados, simulación pausada y reportes conservados al restablecer.

No se garantizan recuperación de un disco dañado, cifrado, concurrencia multiproceso ni
continuidad entre computadoras; son mejoras futuras, no requisitos de esta demostración.

## Resultado verificado de fase 08

252 pruebas backend aprobadas, incluidas cinco de persistencia/reinicio/fallos y las
validaciones anteriores de imágenes, permisos y límites. 28 pruebas frontend aprobadas:
25 unitarias y tres integraciones reales contra el puerto 8018 y una base temporal propia.
TypeScript y compilación Vite correctos. Persiste la advertencia previa de Starlette/HTTPX;
no se añadieron dependencias para silenciarla.

La prueba de procesos reinició dos veces una instancia aislada: conservó foto byte a byte,
ubicación, categoría, referencia/mensaje de alerta generada, estado resuelto e historial.
Las alertas IoT no reaparecieron tras reiniciar; las lecturas/alertas semilla conservaron
sus conteos y solo apareció un reporte adicional. Restablecer conservó el reporte.
También se verificaron cambios persistentes sobre un incidente semilla sin copiar su fila.

Los fallos de escritura se provocaron con transacciones abortadas y un bloqueo real de SQLite;
se comprobó 503, rollback y caché sin cambios incompletos. Se probaron archivo corrupto,
versión desconocida, archivo desaparecido y ruta inválida sin sobrescritura o fallback.
No se llenó el disco físico ni se probó recuperación tras corte eléctrico. La sesión
principal no se cerró, ni se generó su base real durante las pruebas. No hay evidencia
de migración de su memoria antigua; esa funcionalidad no se implementó.
