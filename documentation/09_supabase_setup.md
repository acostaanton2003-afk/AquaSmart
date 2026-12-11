# Validación PostgreSQL en Supabase — fase 02.3.2

## Estado actual: validación y carga cerradas

El usuario completó manualmente las operaciones en Supabase SQL Editor y proporcionó los resultados que se registran aquí. **Codex no abrió una conexión independiente a Supabase, no ejecutó SQL remoto ni obtuvo estos resultados directamente.** La evidencia remota es la confirmación escrita del usuario; no se añaden capturas, registros originales ni valores que no haya comunicado.

Proyecto de validación: aquasmart-validation, referencia pública edetpdjblacfooheyvsa. PostgreSQL 17.12 fue informado por el usuario durante el preflight. El ejecutor revisado quedó registrado en el commit 7375f93. El plan Free y las opciones del panel fueron informados por el usuario; no se realizó una auditoría de facturación ni se contrataron servicios.

## Evidencia remota proporcionada por el usuario

| Operación o campo | Resultado confirmado por el usuario |
| --- | --- |
| Migraciones | MIGRATIONS_APPLIED |
| Integridad | 60/60 |
| Reproducibilidad | 9/9 |
| Total de comprobaciones PostgreSQL | 69/69 |
| Reversión de fixtures de pruebas | fixtures_rolled_back: true |
| Run ID | ad03de0d-464d-42f4-9b76-37d28e9ffc1b |
| Marcador final | validated_checks: 69; last_run_id coincide con el Run ID |
| Carga persistente | Completada, verificada mediante 003_verify.sql |

La reversión corresponde a los fixtures internos de las pruebas. La carga persistente posterior conserva los datos de demostración; no hay contradicción entre fixtures_rolled_back=true y los registros finales.

### Conteos finales reportados

| Tabla | Registros persistentes |
| --- | ---: |
| residentials | 1 |
| sectors | 3 |
| tanks | 3 |
| sensors | 9 |
| sensor_readings | 48 |
| incidents | 3 |
| incident_events | 6 |
| alerts | 3 |
| **Total** | **76** |

Los conteos coinciden con las fuentes locales: tres sectores/tanques, nueve sensores, ocho sensores con seis muestras, tres incidencias, tres eventos iniciales automáticos más tres transiciones y tres alertas. Esto contrasta cantidades esperadas; no representa una consulta remota de Codex ni una revisión independiente del contenido de cada fila.

### Controles reportados en la verificación final

- Ocho tablas con RLS habilitado.
- Ocho funciones con SECURITY DEFINER=false y search_path fijado.
- Trece triggers activos y restricciones validadas.
- Permisos efectivos de esquema, tablas, columnas y funciones restringidos para anon y authenticated.
- Sin políticas RLS de negocio.
- Run ID coincidente con el marcador final.

Data API: el usuario comprobó en el panel **antes de la instalación** que solo public y graphql_public estaban expuestos, sin aquasmart. La consulta SQL devuelve NULL para esa configuración: no es una confirmación SQL de su estado ni prueba de exposición. No se atribuye una nueva inspección del panel al cierre. El RLS automático no pudo confirmarse visualmente; las ocho tablas tienen RLS explícito según la verificación reportada.

Las mediciones e infraestructura son sintéticas. Las alertas son fixtures precalculados y las fotos son NULL. No se afirma conexión a IoT físico, modelo ML entrenado, RA implementada o integración con Aguas de San Pedro.

## Evidencia local de Codex y límites

En este cierre se ejecutaron nuevamente las 15 pruebas Node del generador: 15 aprobadas, 0 fallidas y 0 omitidas. Son pruebas de ensamblado y guardas, distintas de las 69 comprobaciones PostgreSQL ejecutadas manualmente por el usuario.

Además, se contrastaron las fuentes locales: ocho tablas, ocho funciones, trece triggers, ocho declaraciones explícitas de RLS, conteos esperados y suma 76. El manifiesto y sus hashes coinciden con las seis fuentes, y los tres archivos generados coinciden con una reconstrucción en memoria. Sus confirmaciones locales permanecen bloqueadas (dos pares en 01, uno en 02 y uno en 03). No se regeneraron, desbloquearon o modificaron scripts.

Las migraciones validadas, semillas, pruebas SQL, adaptador Auth, generador, configuración de entorno y frontend/backend no cambian en este cierre documental. No se repitieron operaciones remotas ni pruebas/build de la aplicación, cuyo código no cambió.

## Estado de uso y pendientes

El proyecto ya contiene 76 registros persistentes según el usuario. **No volver a ejecutar los instaladores, pruebas o carga inicial sobre esta demo para repetir la validación.** Sus guardas deben rechazar un esquema existente o tablas no vacías. No borrar datos ni quitar guardas; una nueva ejecución de las suites necesita otro entorno vacío, aislado y autorizado.

Los procedimientos siguientes se conservan como referencia de lo ejecutado y de una eventual instalación nueva autorizada. No son una instrucción de repetirlos ahora. La consulta 003_verify.sql es de lectura, pero una nueva operación remota del agente seguiría necesitando autorización específica.

Pendientes: Auth y su adaptador, autoría efectiva por identidad, Storage privado y verificación real de archivos, políticas RLS de negocio y roles de aplicación, concurrencia multi-sesión y conexión de FastAPI. Las pruebas administrativas y los permisos reportados no demuestran todavía acceso correcto con sesiones de usuarios reales.

La siguiente conexión de solo lectura es únicamente una propuesta en [arquitectura](03_architecture.md#propuesta-de-siguiente-fase-lectura-desde-fastapi). No está implementada ni autorizada por este cierre.



## Archivos y orden exacto
Desde la raíz del repositorio:

| Orden | Archivo | Dónde/acción | Resultado de referencia del procedimiento original |
| --- | --- | --- | --- |
| 0 | database/supabase/002_preflight.sql | SQL Editor, archivo completo; solo lectura y autorización inicial separada | JSON preflight: postgres, rol postgres, versión >=14, esquema ausente, public_tables/auth_users/storage_objects = 0, CREATE/TEMP true |
| 1 | database/supabase/generated/01_apply_migrations.sql | SQL Editor, después de revisar preflight y autorizar instalación | MIGRATIONS_APPLIED; ocho tablas vacías, 13 triggers y comentario de identificación |
| 2 | database/supabase/003_verify.sql | SQL Editor, lectura después de instalar | Ocho conteos cero, RLS true, triggers activos, restricciones e índices presentes y permisos API false |
| 3 | database/supabase/generated/02_run_checks.sql | SQL Editor, con autorización de pruebas; archivo completo en una solicitud | Una fila: integrity_passed=60, reproducibility_passed=9, total_passed=69, fixtures_rolled_back=true y run_id |
| 4 | database/supabase/003_verify.sql | SQL Editor, lectura posterior | Ocho conteos nuevamente cero; marcador validated_checks=69 y run_id de la ejecución |
| 5 opcional | database/supabase/generated/03_seed_demo.sql | SQL Editor, solo después de aprobar pruebas y autorizar datos persistentes | Ocho conteos de demo: 1,3,3,9,48,3,6,3 |
| 6 | database/supabase/003_verify.sql | SQL Editor, lectura posterior | Conteos de demo, estado RLS/permisos conservado |

No ejecutar database/supabase/001_auth_references.sql: Auth queda fuera de esta operación. No pegar los archivos de database/tests/ directamente en SQL Editor.

### Comprobar el destino antes de cada operación
Abrir manualmente el proyecto en el panel y cotejar que la URL contenga /project/edetpdjblacfooheyvsa. Confirmar nombre aquasmart-validation y que sea exclusivamente desechable. Un nombre o current_database() = postgres no prueban identidad; SQL no descubre de forma confiable la referencia del panel.

En ajustes Data API, confirmar que aquasmart **no esté en Exposed schemas**. Data API puede seguir habilitada; no desactivar RLS ni activar permisos automáticos. Confirmar plan Free y ausencia de recursos con datos a conservar. La cuenta del Dashboard no es un usuario de auth.users de este proyecto.

En SQL Editor seleccionar rol postgres. No usar claves API/secretas ni sesiones de otros roles para administrar estas migraciones. Ejecutar siempre el archivo completo, sin selección parcial y sin repartirlo entre pestañas o solicitudes.

Detenerse si faltan permisos, la referencia no coincide, hay usuarios/fotos/tablas existentes o el esquema aquasmart ya existe antes de la primera instalación. No borrar ni renombrar objetos para superar guardas.

## Generación local, sin conexiones

Los archivos generated/ ya se generaron localmente para la referencia anterior. Son derivados y están ignorados por Git; se versionan las fuentes, el generador y sus pruebas. El manifiesto registra UUID de validación y SHA-256 de las seis fuentes SQL, no contraseñas.

Generación en otra copia limpia, solo si la carpeta generated/ no existe:
```powershell
$aquasmartValidationId = [guid]::NewGuid().ToString()
node database/tools/build_supabase_runner.mjs --project-ref edetpdjblacfooheyvsa --validation-id $aquasmartValidationId
```
El comando no abre ninguna conexión. Rechaza una carpeta existente para no sobrescribir los archivos revisados. Conservar manifest.json y el validation_id usados para instalar: regenerar con otro UUID no coincidirá con la marca de una base ya inicializada. No regenerar ni borrar artefactos a ciegas si ya hubo operaciones remotas.

Pruebas locales:
```powershell
node --test database/tools/build_supabase_runner.test.mjs
```
Comprueban el ensamblado, las 69 llamadas originales, contenido de casos negativos, rechazos de entradas, confirmaciones bloqueadas, guardas y ausencia de modificaciones a fuentes. No certifican sintaxis ni ejecución PostgreSQL.

Responsabilidades:
- database/tools/build_supabase_runner.mjs: lectura, hashes, expansión controlada de includes y ensamblado de tres operaciones.
- database/tools/supabase-sql.mjs: plantillas pequeñas de guardas, permisos y conteos.
- database/tools/build_supabase_runner.test.mjs: 15 pruebas sin red ni dependencias externas.

## Desbloqueo manual, solo tras autorizar cada operación
Los tres archivos generados contienen declaraciones bloqueadas:
```sql
confirmed_project_ref text := 'RETYPE_PROJECT_REF_HERE';
confirmed_disposable boolean := false;
```
Tras cotejar la URL y autorizar la operación, modificar **todas** sus apariciones en la copia del SQL que se ejecutará:
```sql
confirmed_project_ref text := 'edetpdjblacfooheyvsa';
confirmed_disposable boolean := true;
```
01 tiene dos bloques de confirmación; 02 y 03 uno cada uno. No cambiar expected_project_ref, expected_validation_id, source_digest ni el resto de guardas.

Este desbloqueo es confirmación humana, no autorización para que el agente ejecute remotamente. Antes de continuar con otro archivo, revisar el resultado y autorizar esa siguiente operación. No copiar secretos en el editor.

## Qué hace cada operación

### 01: instalación atómica
El generador extrae únicamente la envoltura BEGIN/COMMIT de las dos migraciones originales y las combina en una transacción nueva con guardas previas y posteriores. No cambia el contenido de sus tablas/funciones ni agrega Auth. Si un archivo falla, no queda la otra mitad instalada.

Exige base postgres, rol postgres, versión compatible, roles Supabase previstos, ausencia del esquema, cero usuarios/objetos Storage y cero tablas en public. Tras crear el esquema, revoca también acceso a anon/authenticated y guarda un comentario JSON con propósito, referencia, UUID y hashes. No concede permisos de aplicación, no desactiva RLS y no usa acceso privilegiado por API.

La marca es una etiqueta del administrador, no una identidad criptográfica de Supabase. No protege si se instala deliberadamente en otro proyecto o si un administrador la modifica. Por eso exige comprobación externa y proyecto dedicado.

Los controles de permisos fueron confirmados por el usuario; ante cualquier ejecución futura: un error del proveedor no se soluciona quitando una guarda o usando grants amplios.

### 02: 60 + 9 comprobaciones con reversión observable
Las originales exigen psql y aquasmart_test. Se conservan sin cambios; el nuevo recurso reemplaza esa envoltura local por las guardas remotas revisadas e incluye exactamente sus cuerpos y semillas. La generación falla si cambian las envolturas, queda un metacomando, cambia el número de comprobaciones o aparecen transacciones no previstas.

El ejecutor es una función en pg_temp, exclusiva de la sesión, no una función RPC de aplicación. Cada suite se ejecuta en un bloque con EXCEPTION:
1. Ejecuta íntegro el cuerpo original mediante SQL dinámico.
2. Comprueba que el helper registró 60 o 9 éxitos.
3. Provoca una excepción con código exclusivo ZV001 o ZV002 para revertir todos los fixtures/auxiliares de ese bloque.
4. Solo captura ese código intencional; cualquier otro error aborta.
5. Verifica que las ocho tablas vuelvan a cero.
6. Devuelve los conteos y run_id como último resultado SQL, sin depender de que el editor muestre mensajes NOTICE antes de un ROLLBACK.

El mecanismo usa la reversión de bloques EXCEPTION de [PL/pgSQL](https://www.postgresql.org/docs/current/plpgsql-control-structures.html). Es reversión transaccional de fixtures, aunque el recurso no termina con ROLLBACK como los originales. Las variables retienen el conteo; los cambios del bloque se revierten.

El archivo inicializa el espacio temporal y define la función temporal; debe ejecutarse completo en una misma sesión. Bloquea las ocho tablas con timeout de bloqueo de cinco segundos para impedir escrituras concurrentes durante la validación. Si el editor no mantiene esa sesión, fallará: no declarar aprobación. No necesita guardar funciones nuevas en aquasmart.

Una ejecución exitosa actualiza SOLO la marca administrativa del esquema con validated_checks, fecha y run_id. Es metadato persistente de la evidencia; los fixtures y helpers se revierten. Si falla, no se registra éxito para ese intento. No confundir un resultado/marcador de una ejecución anterior con el intento actual.

Guardas adicionales: propietario previsto, UUID/hashes coincidentes, ocho relaciones exactas, 13 triggers habilitados, RLS habilitado, sin SECURITY DEFINER y sin privilegios API de esquema/tablas/columnas/funciones para anon/authenticated. El usuario confirmó estos controles en su ejecución; Codex solo verificó localmente el generador y las fuentes.

### 03: datos persistentes opcionales
Exige tablas vacías y una marca con 69 comprobaciones aprobadas para ese UUID/hashes. Inserta el seed original en una transacción y comprueba las restricciones diferidas antes del COMMIT.

Una vez cargados datos persistentes, volver a ejecutar 02 o 03 debe ser rechazado por la guarda de vacío. No los borrar para superar el rechazo. La reproducibilidad de semillas ya se verifica cargándolas dos veces dentro de la segunda suite con reversión. El seed original conserva su diseño repetible, pero este envoltorio de carga inicial es deliberadamente más restrictivo.

Los datos siguen siendo sintéticos; las alertas son precalculadas, no un motor de análisis. Las fotos son NULL. Los conteos esperados están en [database/README.md](../database/README.md).

## Consultas y evidencia que se debe revisar
002_preflight.sql devuelve un único JSON de lectura. 003_verify.sql devuelve otro con:
- Base, rol y comentario de validación.
- Conteos actuales y los esperados para demo.
- Ocho tablas, propietarios y banderas RLS.
- PK/FK/CHECK/UNIQUE, validación de restricciones e índices.
- Definición/estado de triggers y características de funciones.
- Privilegios efectivos de esquema, tablas, columnas y funciones para anon/authenticated.
- Políticas RLS actuales y valor de esquemas expuestos si está disponible en esa sesión.

Se esperan 13 triggers de usuario activos (además de los internos de FK), ocho funciones de dominio SECURITY INVOKER, RLS habilitado y permisos API false. No debe haber políticas permisivas de negocio todavía. rls_forced puede ser false: no cambiarlo para poder probar como propietario. La lectura administrativa no demuestra comportamiento con usuarios Auth.

Si api_exposed_schemas_in_this_session es NULL, el dato no está comprobado; revisar el panel. Esa variable de sesión no reemplaza la configuración efectiva del proveedor.

Registrar commit de fuentes, source_digest/validation_id, versión real, rol, resultado de cada operación, run_id, 60/9/69 y conteos posteriores. Compartir solo resultados saneados. Un mensaje Success sin la fila de 69 y reversión no es evidencia suficiente. Los fallos se registran como fallos, no se omiten.

## Secretos, permisos y pendientes
No se necesita una conexión PostgreSQL del equipo en esta ruta; por eso no se agregaron variables privadas ni dependencias. No compartir contraseñas, cadenas completas, secret keys, claves privadas o tokens. No poner secretos en VITE_ ni en SQL. URL/referencia y clave publishable son información pública de aplicación, pero ninguna clave se necesita para estos archivos.

Si posteriormente se autoriza un cliente directo, configurar credenciales solo localmente mediante variables de proceso/gestor privado o archivo .env ignorado, con TLS; nunca solicitarlas por chat. Esa alternativa requerirá implementación/revisión separada. El backend actual no carga .env ni conecta a PostgreSQL.

Data API habilitada no implica acceso concedido; conservar aquasmart fuera de Exposed schemas y permisos automáticos deshabilitados. No otorgar permisos para sortear un error. Mantener el RLS explícito; no dar por confirmado visualmente el modo automático. Fuentes oficiales: [SQL Editor/funciones](https://supabase.com/docs/guides/database/functions), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) y [esquemas](https://supabase.com/docs/guides/api/using-custom-schemas).

Tras las 69 aprobadas reportadas siguen pendientes: autenticación efectiva, autorización por identidad/columnas, eliminación Auth con triggers bajo el rol gestor, políticas de negocio, Storage privado/MIME/EXIF/retención, concurrencia multi-sesión y verificación desde clientes ordinarios. No ejecutar el adaptador Auth ni borrar usuarios para experimentar.

## Cierre documental y siguiente paso

Este cierre registra evidencia proporcionada por el usuario y verifica fuentes localmente; no ejecuta SQL remoto. Los scripts generados conservan sus confirmaciones bloqueadas. No se modifican migraciones, datos, permisos, frontend ni backend, ni se instalan dependencias.

El siguiente paso es revisar y registrar manualmente este cierre documental antes de autorizar la propuesta de lectura desde FastAPI descrita en arquitectura. No repetir los scripts de instalación, pruebas o carga sobre las tablas pobladas.

Las pruebas de aplicación y el build no se repiten en este cierre porque solo cambia documentación. No se ensayan Auth, Storage, concurrencia ni acceso del futuro rol de aplicación: siguen pendientes de una fase autorizada.

Verificaciones locales finales: 41 enlaces locales válidos; git diff --check sin errores; revisión de patrones comunes de secretos sin hallazgos y ningún .env real versionado (no es una auditoría exhaustiva). Se confirmaron las exclusiones de .env, entorno virtual, dependencias, build y derivados generados. Git inicial limpio en 7375f93; el cierre deja únicamente ocho archivos Markdown modificados, sin cambios en SQL ni aplicación.

Conviene un commit documental independiente; no se ejecutan commits ni pushes.

Summary:
```text
docs: record PostgreSQL validation and demo data closure
```

Description:
```text
Registra la validación manual de Supabase proporcionada por el usuario y su Run ID.
Distingue las 69 comprobaciones PostgreSQL de las 15 pruebas locales y documenta los 76 registros sintéticos.
Actualiza el estado, las limitaciones y la propuesta de lectura de FastAPI con un rol dedicado.
Conserva las migraciones validadas y los scripts locales bloqueados.
```
