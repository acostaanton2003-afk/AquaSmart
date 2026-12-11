# Validación PostgreSQL en Supabase — fase 02.3.2

## Estado real y alcance
El usuario creó manualmente aquasmart-validation, Free, referencia pública edetpdjblacfooheyvsa. Reporta Data API habilitada, permisos automáticos de API deshabilitados, RLS automático habilitado y sin integración GitHub. Es información proporcionada por el usuario, **no verificada remotamente**.

La fase 02.3.1 está registrada en 7f4815f. Esta entrega prepara un ejecutor funcional local y consultas SQL, sin conectarse a Supabase. Pasaron 15 pruebas del generador; **0 pruebas PostgreSQL ejecutadas**. Migraciones, semillas, los dos tests locales y adaptador Auth originales permanecen intactos.

No hace falta PostgreSQL completo, Docker, Supabase CLI, un cliente nuevo ni credenciales PostgreSQL: usar Node ya instalado para ensamblar archivos y SQL Editor para la ejecución manual autorizada. No se conecta FastAPI ni se modifica frontend. No ejecutar nada remoto hasta recibir autorización específica para esa operación y comprobar el destino.

## Archivos y orden exacto
Desde la raíz del repositorio:

| Orden | Archivo | Dónde/acción | Resultado esperado, no observado todavía |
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

Los límites de permisos gestionados siguen pendientes de ejecución: un error del proveedor no se soluciona quitando una guarda o usando grants amplios.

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

Guardas adicionales: propietario previsto, UUID/hashes coincidentes, ocho relaciones exactas, 13 triggers habilitados, RLS habilitado, sin SECURITY DEFINER y sin privilegios API de esquema/tablas/columnas/funciones para anon/authenticated. Todo esto se verificará realmente al ejecutar; aquí solo pasó el test del generador.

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

Data API habilitada no implica acceso concedido; conservar aquasmart fuera de Exposed schemas y permisos automáticos deshabilitados. No otorgar permisos para sortear un error. Mantener RLS automático y explícito. Fuentes oficiales: [SQL Editor/funciones](https://supabase.com/docs/guides/database/functions), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security) y [esquemas](https://supabase.com/docs/guides/api/using-custom-schemas).

Siguen pendientes aun si las 69 pasan: autenticación efectiva, autorización por identidad/columnas, eliminación Auth con triggers bajo el rol gestor, políticas de negocio, Storage privado/MIME/EXIF/retención, concurrencia multi-sesión y verificación desde clientes ordinarios. No ejecutar el adaptador Auth ni borrar usuarios para experimentar.

## Resultado de esta entrega y próximo paso
Git inicial limpio y fase 02.3.1 confirmada en 7f4815f. Generación local terminada y 15 pruebas Node aprobadas; 69 pruebas PostgreSQL sin ejecutar, cero operaciones remotas y cero instalaciones. Fuentes SQL originales y frontend/backend sin cambios.

La preparación autorizada de fase 02.3.2 está lista; la validación real de esa misma fase queda pendiente de autorización específica. **Siguiente paso exacto:** autorizar únicamente la consulta de lectura database/supabase/002_preflight.sql en el proyecto indicado. Revisar su resultado antes de autorizar 01, luego 02 y, opcionalmente, 03. No hay autorización implícita de escritura remota.

## Registro local y commit recomendado
Archivos nuevos para versionar: database/tools/build_supabase_runner.mjs, database/tools/supabase-sql.mjs, database/tools/build_supabase_runner.test.mjs, database/supabase/002_preflight.sql y database/supabase/003_verify.sql.

Archivos existentes modificados: .gitignore, AGENTS.md, README.md, database/README.md, documentation/04_development_roadmap.md, documentation/07_codebase_guide.md y este documento. Son doce archivos candidatos. Los tres SQL derivados y manifest.json están ignorados; se regeneran desde fuentes revisadas y no contienen credenciales.

Verificaciones reales: 15 pruebas Node aprobadas, sin omisiones; comprobación de sintaxis JavaScript; revisión léxica de once archivos SQL, incluidas fuentes y derivados (no es parser PostgreSQL); 60 + 9 comprobaciones originales presentes; enlaces locales válidos; diff --check correcto; revisión de patrones comunes de secretos sin hallazgos, no auditoría exhaustiva; exclusiones correctas. Las seis fuentes SQL originales, frontend/backend y .env.example no cambiaron. No se repitieron las pruebas de aplicación/build porque esa aplicación no cambió.

La generación local usa validation_id 5f6aeee4-ec86-48d7-9dae-565a7adcbc2c. Conservar su manifest.json para esta instalación. Es un identificador no secreto, no una credencial.

Conviene realizar el commit manual de estos doce archivos ahora, antes de la primera operación remota, para fijar una versión revisada del ejecutor. No se ejecutaron commits ni pushes.

Summary:
```text
feat: add guarded Supabase validation runner
```

Description:
```text
Agrega un generador local sin dependencias para migraciones, pruebas y semillas en SQL Editor.
Conserva las 69 comprobaciones y añade guardas de destino, permisos y reversión de fixtures.
Incluye preinspección y verificación de tablas, restricciones, triggers y RLS.
Verifica el generador con 15 pruebas locales; la ejecución remota permanece pendiente.
```
