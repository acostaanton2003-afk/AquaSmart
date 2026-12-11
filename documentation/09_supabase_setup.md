# Preparación de Supabase y validación real — fase 02.3.1

## Estado, alcance y decisión

Esta fase **solo prepara y documenta**. No se crearon cuentas/proyectos, no se conectó una base remota, no se instaló software y no se ejecutó SQL en PostgreSQL. Las 69 comprobaciones siguen pendientes. El contenido describe pasos futuros que requieren autorización de fase 02.3.2 antes de realizarlos.

Git inicial limpio, con fase 02.2 registrada en ccd3b0c (feat: add PostgreSQL schema and synthetic demo fixtures). Se revisaron las seis fuentes SQL, el modelo y las guías existentes.

Recomendación: un proyecto Free de Supabase exclusivo para validación académica, sin datos que deban conservarse, con su esquema aquasmart fuera de la Data API. Usar primero el navegador para administración y, en la próxima fase, preparar un ejecutor de pruebas con aislamiento equivalente al local. No instalar un servidor local por anticipación. Los scripts actuales de prueba no son ejecutables tal cual en el SQL Editor ni contra la base habitual postgres.

Para conocer tablas, unidades y SQL existente, consultar [diseño](08_database_design.md), [guía del código](07_codebase_guide.md) y [database/README.md](../database/README.md). No se duplica su diccionario.

## Viabilidad del plan gratuito

La [página oficial de precios](https://supabase.com/pricing), consultada el 10 de diciembre de 2026, publica Free a USD 0/mes, 500 MB de base de datos, 1 GB de archivos, límite de dos proyectos activos y pausa tras una semana de inactividad. Confirmar en el panel el alcance de esos límites por cuenta/organización y las condiciones efectivas al crear: no asumir que quedan plazas libres ni gratuidad permanente.

Nuestros fixtures son pequeños (48 lecturas, no millones) y no contienen fotos; Free es un candidato razonable para validar, no una garantía de capacidad medida. Comprobar también transferencia, conexiones, restauración, retención, región y condiciones de uso. No contar con ramas de base de datos gratuitas, backup garantizado o complementos incluidos sin verificarlo.

Si la cuenta solo ofrece una opción de pago, un complemento pago o no tiene proyecto gratuito disponible, detenerse y evaluar alternativas. No iniciar pruebas Pro ni contratar dominio, IPv4 dedicado, mayor compute u otros extras. Preparar restauración reproducible desde scripts y confirmar disponibilidad antes de una exposición.

## Compatibilidad: revisión razonada, todavía sin prueba real

| Archivo | Evaluación de lectura | Condiciones/riesgos que faltan comprobar |
| --- | --- | --- |
| migrations/001_create_schema.sql | UUID, numeric, timestamptz, JSONB, índices y FK compuestas son construcciones PostgreSQL convencionales; no pide extensiones. | Versión real, permiso de crear esquema/tablas y rol propietario. Se aplica una vez; repetir falla por esquema existente. |
| migrations/002_integrity_rules.sql | PL/pgSQL, triggers de fila y constraint trigger diferido, con SECURITY INVOKER y search_path fijo. | Creación/ejecución con roles administrados, orden y comportamiento de triggers, errores al COMMIT, bloqueo y concurrencia. |
| seeds/001_demo_data.sql | SQL convencional; identificadores y fechas fijos, source demo_seed, sin auth.users ni fotos. | Usar transacción exterior para carga persistente; repetir y comprobar huellas. DO NOTHING no corrige datos alterados. |
| tests/001_integrity.sql | 60 comprobaciones preparadas, con excepciones SQLSTATE, objetos temporales y ROLLBACK. | Contiene metacomandos psql, confirmación y nombre aquasmart_test; incompatible sin adaptación con SQL Editor/base postgres. Requiere tablas vacías y privilegios de administrador/propietario de pruebas. |
| tests/002_seed_reproducibility.sql | 9 comprobaciones preparadas, semilla dos veces y comparación de contenido completo por tabla. | Mismas incompatibilidades del ejecutor; requiere una sesión coherente y no poblar persistentemente antes. |
| supabase/001_auth_references.sql | Separa FK Auth del PostgreSQL general; no crea identidades. | Necesita auth.users, roles anon/authenticated y permisos REFERENCES. No es idempotente ni autentica usuarios por sí solo. Aplicación y pruebas de borrado quedan pendientes. |

Los tipos y restricciones no requieren superusuario completo por su naturaleza, pero eso no demuestra que el rol seleccionado en el proyecto tenga todos los permisos necesarios. Revisar el rol real con current_user y no intentar modificar roles gestionados para forzar la ejecución. Referencia: [roles de Supabase](https://supabase.com/docs/guides/database/postgres/roles).

### Problemas concretos detectados

1. **SQL no equivale a psql.** Los archivos de prueba usan \set, \if, \gset, \ir, \echo y \quit; son funciones del cliente [psql](https://www.postgresql.org/docs/current/app-psql.html). El SQL Editor ejecuta SQL en el navegador; no incluye archivos locales ni interpreta esos metacomandos.
2. **Nombre de la base.** Las pruebas exigen current_database() = aquasmart_test. Las conexiones habituales documentadas por Supabase apuntan a postgres. Verificar el valor real; no cambiar el nombre, crear otra base o borrar la guarda como atajo.
3. **Esquema fijo.** Migraciones, semillas, funciones y pruebas usan aquasmart explícitamente. Cambiar SET search_path no las redirige a otro esquema. Usar otro esquema exige una adaptación completa revisada, no reemplazar dos líneas.
4. **Sesiones/resultado.** Las pruebas usan pg_temp, transacciones y salida anterior al ROLLBACK. No distribuir partes entre ejecuciones del editor, asumir que conserva sesión o aceptar un mensaje genérico de éxito como 60/9 aprobadas.
5. **Commit dentro de scripts.** Migraciones y adaptador tienen BEGIN/COMMIT propios. No incluirlos dentro del bloque de pruebas que termina en ROLLBACK: podrían cerrar la transacción y persistir cambios. Las pruebas solo incluyen semillas sin COMMIT y auxiliares temporales.
6. **RLS y propietario.** Habilitar RLS sin políticas deja a clientes ordinarios sin acceso, pero el propietario suele eludir RLS. Pasar pruebas como administrador no demuestra aislamiento de anon/authenticated. Ver [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security).
7. **Permisos invocador/Auth.** Las funciones consultan/modifican tablas como invocador. Una eliminación de auth.users con SET NULL puede activar triggers bajo un rol gestionado sin acceso suficiente a aquasmart. Es un riesgo derivado del código, no un fallo demostrado: probarlo antes de afirmar que la anonimización funciona. No resolverlo con grants amplios, desactivación de RLS o uso de claves privilegiadas.
8. **Identidad pendiente.** El esquema general acepta UUID de autor/actor sin FK Auth; el adaptador agrega existencia referencial, pero no prueba que el actor sea el usuario de la sesión. Faltan autorización de operaciones/columnas y políticas.
9. **Semillas y pruebas.** Las pruebas cargan sus propios fixtures. Si se cargan datos persistentemente antes, su requisito de tablas vacías falla. Conservar ese rechazo y cambiar el orden de trabajo, no vaciar datos valiosos para pasar.

No se cambió ninguno de los seis scripts para ocultar estas limitaciones.

## Estrategia de aislamiento y ejecución recomendada

### Opción principal: proyecto dedicado, validación desde navegador

Un proyecto desechable dedicado evita cargar un servidor en las computadoras del equipo. Debe estar separado de cualquier demo o aplicación con datos a conservar. En esta fase no existe y no se crea.

En fase 02.3.2 habrá que autorizar y preparar un ejecutor SQL para ese proyecto. Los dos archivos originales con guardas locales permanecen intactos; la adaptación será un archivo/recurso distinto, revisable y sin nuevas tablas de negocio. No es una nueva implementación en esta fase.

Requisitos del futuro ejecutor:
- Confirmación explícita del proyecto desechable y su referencia, cotejada con el panel/URL del navegador por el usuario. El nombre visible del proyecto y current_database() no identifican por sí solos el destino.
- Una marca administrativa de propósito de validación e identificador esperado en el esquema (por ejemplo, un comentario de esquema), comprobada antes de DML. Es una etiqueta asignada por administrador, no un identificador automático de Supabase ni un secreto. Complementa la verificación externa; no la sustituye.
- Verificar base/usuario/propietario, esquema esperado, ocho tablas esperadas y que TODAS estén vacías. Ante destino inesperado, marca ausente, objetos no previstos o datos existentes: abortar sin modificar nada.
- Conservar las 60 y 9 comprobaciones y sus condiciones SQLSTATE. Expandir los includes de semillas dentro del recurso de pruebas, con contenido rastreable a la versión original; no quitar comprobaciones para que el editor las acepte.
- Conservar transacción y ROLLBACK, encapsular auxiliares temporales y prohibir COMMIT, migraciones o SQL de Auth dentro del bloque de prueba.
- Ejecutar cada suite completa en una sola sesión/transacción; no seleccionar fragmentos en el editor. Registrar conteos y evidencia inequívoca de que las aserciones terminaron y la reversión se realizó.
- Si el editor no permite observar 60 y 9 resultados con fiabilidad, no declarar éxito: usar la conexión autorizada de la opción siguiente.
- Verificar antes/después que las ocho tablas siguen vacías; los metadatos del esquema inicializado permanecen, los fixtures de pruebas no.

El aislamiento es el proyecto físico dedicado más las guardas, permisos y transacciones. Un esquema con un nombre de prueba y ROLLBACK no protegen por sí solos frente a un administrador que ejecuta SQL sobre el destino equivocado. No ejecutar pruebas sobre auth/storage ni sobre proyectos con datos valiosos.

### Conexión PostgreSQL autorizada, sin servidor local

Un cliente PostgreSQL ya disponible o instalado después de autorización permite usar archivos, detectar errores y conservar resultados. No requiere instalar un servidor, Docker ni Supabase CLI. No se instaló ese cliente ahora.

Obtener host/puerto/usuario desde **Connect** del proyecto. Preferir conexión directa para migraciones cuando la red soporte el destino; si solo hay IPv4, evaluar el pooler en modo sesión según la documentación. Evitar el modo transacción para esta validación con estado de sesión y archivos múltiples; no se afirma que toda transacción SQL falle en ese modo. Utilizar TLS y validación de certificado conforme al cliente/proveedor; no desactivar SSL ante errores. [Conexiones oficiales](https://supabase.com/docs/guides/database/connecting-to-postgres).

La conexión remota no elimina el bloqueo de la guarda aquasmart_test. También necesita el ejecutor autorizado con las guardas equivalentes descritas. No pasar las credenciales del propietario a la aplicación; la administración de pruebas y la futura identidad de FastAPI son responsabilidades distintas.

### Si no es posible el aislamiento gratuito

No compartir un proyecto con datos a conservar solo por ahorrar una plaza. Si no hay proyecto independiente gratuito ni posibilidad de adaptar/revisar guardas, mantener las pruebas pendientes.

Alternativa mínima local futura: servidor PostgreSQL compatible y cliente psql, sin Docker, con una base aislada aquasmart_test y un propietario solo para pruebas. Permite usar los scripts actuales sin cambiar sus guardas. Requiere autorización e instalación posterior; demanda recursos adicionales. Otro PostgreSQL gratuito solo sería aceptable tras verificar condiciones y aislamiento; no se añade otro proveedor por anticipación.

## Procedimiento del estudiante — realizar únicamente tras autorización futura

### 1. Cuenta y acceso
Abrir [Supabase Dashboard](https://supabase.com/dashboard). Si no tiene cuenta, crearla y completar el acceso siguiendo el flujo oficial. Guardar recuperación/contraseñas en un gestor privado. No compartir el acceso ni enviar credenciales por chat.

### 2. Proyecto de desarrollo/validación
Seleccionar una organización con plan Free efectivo y elegir crear proyecto. Usar un nombre descriptivo como aquasmart-validation; no identifica de forma segura el destino. Confirmar región apropiada para el equipo, plan y opciones mostradas. Generar una contraseña de base de datos fuerte y guardarla privadamente. Esperar a que el panel muestre disponibilidad.

No seleccionar extras pagados; si el panel exige pago, detenerse. Este proyecto será inicialmente solo de validación, con datos desechables y sin usuarios reales. La creación todavía no está autorizada en fase 02.3.1.

### 3. Confirmar costo y aislamiento
Verificar límites disponibles, referencia única del proyecto y ausencia de aplicaciones/datos a preservar. No agregar aquasmart a los esquemas expuestos de Data API ni habilitar integraciones. Conservar la configuración de RLS; no hacer públicas las tablas o fotos. Un proyecto que luego tenga datos a conservar deja de ser destino válido de estas pruebas.

### 4. Identificar información pública y privada
Localizar URL del proyecto y publishable key en el diálogo Connect o la sección de API Keys/ajustes correspondiente. El nombre de las opciones puede cambiar; usar [la guía oficial de claves](https://supabase.com/docs/guides/getting-started/api-keys). Identificarlas no obliga a copiarlas a la aplicación todavía.

La contraseña y los parámetros privados de PostgreSQL se gestionan por separado en Connect/ajustes de base de datos. No copiar una cadena completa a SQL Editor, conversación, capturas o repositorio.

### 5. Abrir SQL Editor
Desde el menú del proyecto, abrir **SQL Editor** y crear una consulta. Comprobar referencia del proyecto en la página antes de ejecutar. Revisar usuario/rol seleccionado; no asumir privilegios por el nombre del panel.

Preinspección de lectura, solo cuando exista el proyecto autorizado:
```sql
SELECT current_database() AS database_name,
       current_user AS execution_role,
       current_setting('server_version') AS postgres_version;

SELECT nspname
FROM pg_namespace
WHERE nspname = 'aquasmart';
```
El esquema no debería existir antes de la primera migración. Si existe, detenerse y revisar el historial; no borrarlo ni añadir IF NOT EXISTS para ignorarlo. Registrar la versión real, sin afirmar una versión por la documentación general.

### 6. Preparar el destino de pruebas
Confirmar otra vez que es el proyecto desechable. En fase 02.3.2 se deberá preparar/revisar el ejecutor y las guardas equivalentes antes de ejecutar pruebas. No pegar los archivos de tests actuales en el editor.

Mantener esquemas gestionados auth/storage intactos. El esquema de aplicación será aquasmart, con sus objetos completamente cualificados. No crear perfiles, usuarios falsos o tablas auxiliares permanentes para facilitar fixtures.

### 7. Aplicar migraciones generales
Solo tras autorizar la ejecución externa: pegar completo migrations/001_create_schema.sql, revisar y ejecutar una vez; después hacer lo mismo con migrations/002_integrity_rules.sql. Cada archivo debe llegar a su COMMIT sin errores. No ejecutar solo una selección ni volver a aplicar un archivo exitoso.

No incluir el adaptador Auth todavía en la validación estructural general. Si hay un error, conservar código SQLSTATE y mensaje saneado, detener la secuencia y revisar el estado de la transacción. Una migración exitosa no se revierte por el ROLLBACK de pruebas posteriores.

### 8. Cargar fixtures dentro de las pruebas
Dejar las ocho tablas vacías. El ejecutor futuro incluirá seeds/001_demo_data.sql dentro de cada transacción de pruebas. No cargar aún los fixtures persistentemente. Así se cumple la demostración de inserción sin contaminar la base ni romper la guarda de vacío.

### 9. Ejecutar las dos suites
Ejecutar primero integridad y luego reproducibilidad con el ejecutor revisado para Supabase, una suite completa por ejecución. Las originales siguen siendo para psql + aquasmart_test. Esperar 60 y 9 comprobaciones, sin omitir ninguna; errores negativos esperados se capturan por el helper. Un error no capturado significa fallo y no debe ignorarse.

No hay todavía un ejecutor Supabase listo en el repositorio. Si no se autorizó su preparación, este paso permanece bloqueado; no improvisar eliminando guardas. El resultado de esta fase es el plan, no la ejecución de esos pasos.

### 10. Verificar reversión y poblar demo después
Tras cada suite, consultar los conteos de todas las tablas: deben volver a cero. No aceptar solo ROLLBACK impreso como prueba de que toda la suite pasó.

Cuando las pruebas terminen correctamente y se autorice mantener fixtures de demo, cargar la semilla de forma atómica: en el editor, una consulta con BEGIN;, el contenido COMPLETO del seed y COMMIT; al final. No incluir los metacomandos de pruebas. Con cliente psql, la alternativa es --single-transaction sobre el archivo semilla.

Repetir la carga una vez y comparar contenido completo, además de conteos. No reiniciar o limpiar datos editados para ocultar diferencias. Las cantidades esperadas son:
residentials 1, sectors 3, tanks 3, sensors 9, sensor_readings 48, incidents 3, incident_events 6, alerts 3.

Consulta de conteos para comprobar ceros tras tests o fixtures después de carga autorizada:
```sql
SELECT 'residentials' AS entity, count(*) AS rows FROM aquasmart.residentials
UNION ALL SELECT 'sectors', count(*) FROM aquasmart.sectors
UNION ALL SELECT 'tanks', count(*) FROM aquasmart.tanks
UNION ALL SELECT 'sensors', count(*) FROM aquasmart.sensors
UNION ALL SELECT 'sensor_readings', count(*) FROM aquasmart.sensor_readings
UNION ALL SELECT 'incidents', count(*) FROM aquasmart.incidents
UNION ALL SELECT 'incident_events', count(*) FROM aquasmart.incident_events
UNION ALL SELECT 'alerts', count(*) FROM aquasmart.alerts;
```

### 11. Adaptador Auth y seguridad posterior
Solo en una etapa que autorice expresamente Auth, aplicar supabase/001_auth_references.sql una vez, después de las migraciones generales y de validar referencias existentes. Los fixtures actuales tienen autores nulos y no requieren cuentas.

No insertar a mano en auth.users. Probar creación de identidad mediante Auth autorizado, FK inválida, coincidencia actor/sesión, eliminación/anonimización bajo el rol real y que los triggers no fallen por permisos. Esa validación amplía las 69 pruebas, no está incluida en ellas.

### 12. Registrar evidencia sin secretos
Conservar commit de scripts usados, versión de PostgreSQL, método de ejecución, rol no sensible, resultado de cada archivo, conteos 60/9, salida de ROLLBACK y conteos finales. Incluir fallos y comprobaciones pendientes, no solo capturas de éxito. Sanear errores y capturas: sin contraseñas, cadenas completas, tokens o claves privadas. Un project ref no es una contraseña, pero no es necesario publicarlo para demostrar el resultado.

Si un resultado no puede observarse en el editor, cambiar al cliente autorizado con registro local saneado; no asumir que pasó. Registrar Auth/RLS/Storage/concurrencia en grupos separados.

## Configuración segura: datos públicos, secretos y variables

| Información | Clasificación | Tratamiento |
| --- | --- | --- |
| URL HTTPS del proyecto / referencia | Pública, identifica destino | Puede usarse en configuración pública futura; no concede acceso por sí sola. |
| Publishable key | Pública, no una contraseña | Puede estar en cliente solo con permisos/RLS revisados. No sustituye sesión Auth. |
| Legacy anon key | Clave pública heredada | No confundir con service_role; preferir publishable para una integración nueva conforme al proveedor. |
| Contraseña PostgreSQL y cadena que la incluye | Secreta | Gestor privado/almacén de secretos local o del servidor; nunca frontend, chat o Git. |
| Secret key, service_role, claves privadas de firma | Secretas y privilegiadas | No necesarias en esta fase; no solicitarlas ni copiarlas. No usar como atajo para saltar RLS. |
| Tokens/sesiones y URLs firmadas de fotos | Sensibles | No versionar ni incluir en logs, capturas compartidas o datos públicos. |

La [documentación de claves](https://supabase.com/docs/guides/getting-started/api-keys) distingue publishable y secret; las secret keys usan acceso privilegiado que omite RLS. No convertir una clave privada en variable VITE_: todas esas variables son públicas.

No se modifica .env.example ahora: no hay integración Supabase ni nuevas variables necesarias. Cuando se autorice el cliente, URL y publishable key podrán tener nombres como VITE_SUPABASE_URL y VITE_SUPABASE_PUBLISHABLE_KEY en frontend/.env.local, con referencias genéricas en su plantilla. Son nombres futuros propuestos, no configuración leída por el código actual.

Una conexión PostgreSQL futura de servidor tendrá secretos fuera del frontend, en configuración privada del backend o gestor de secretos. backend/.env está ignorado, pero el backend actual no carga ese archivo automáticamente. No añadir variables esperando una integración inexistente. Evitar cadenas completas en comandos/historial; usar el diálogo seguro del cliente y contraseña por entrada privada. Mantener TLS, incluido certificado cuando corresponda; no subir el archivo de contraseñas del cliente.

## Permisos, autenticación y fotos

**En scripts, todavía sin aplicar:** ocho tablas con RLS, revocaciones PUBLIC, sin políticas permisivas, funciones SECURITY INVOKER y restricciones de integridad. **Preparado:** UUID de actor, metadatos de foto y adaptador Auth. **Pendiente:** roles y políticas efectivos, identidad, operaciones autorizadas, Storage y pruebas con usuarios.

- Mantener aquasmart fuera de esquemas expuestos. Exponer un esquema en Data API y conceder permisos son pasos independientes y requieren revisión. [Esquemas personalizados](https://supabase.com/docs/guides/api/using-custom-schemas).
- Más adelante, roles operator/simulator de aplicación se asignarán administrativamente, no mediante metadatos editables por el usuario. Inicio de sesión no da privilegios de operador. Auth identifica al usuario; la clave pública identifica la aplicación.
- Probar anon, authenticated sin privilegios y usuarios con permisos. La prueba actual solo verifica que RLS esté habilitado; no comprueba políticas de acceso. El resultado como propietario no vale como prueba negativa de un usuario ordinario.
- Evitar grants generales al esquema/tablas/funciones o SECURITY DEFINER como solución automática. Un cliente limitado necesita permisos y políticas para las operaciones internas de los triggers; deben diseñarse explícitamente.
- Para fotos, crear en una fase posterior un bucket privado, políticas por identidad/incidencia y URLs firmadas cortas; probar que terceros no leen, listan ni modifican archivos. Un bucket público no cumple ese propósito. [Buckets y acceso](https://supabase.com/docs/guides/storage/buckets/fundamentals).
- Verificar contenido JPEG/PNG, límite de 5 MiB, EXIF y compensación/retención. Los fixtures actuales tienen fotos nulas. Crear una tabla o FK no configura Storage.

No compartir contraseñas, cadenas de conexión completas, secret keys, service_role ni claves privadas para pedir ayuda. Basta comunicar un SQLSTATE y mensaje saneado cuando sea necesario.

## Errores y respuestas seguras

| Síntoma | Interpretación/acción |
| --- | --- |
| Error cerca de una barra invertida | Se pegó un archivo psql en SQL Editor. No eliminar líneas para continuar; usar el ejecutor revisado. |
| La guarda rechaza postgres | Comportamiento seguro esperado de pruebas locales. No renombrar base ni cambiarla a un literal genérico. |
| 42P06 / objeto existente | Posible reaplicación o destino no vacío. Revisar historial y objetos; no usar DROP ni IF NOT EXISTS para ocultarlo. |
| 42501 / permission denied | Revisar rol, propiedad, permisos y RLS. No desactivar RLS ni usar una clave que lo evite. |
| 23503, 23505 o 23514 | Pueden ser rechazo esperado dentro del helper; fuera de él son fallos que detienen el proceso. |
| 25P02 / transacción abortada | Resolver la causa y terminar esa transacción con ROLLBACK en la conexión correspondiente; no tomar el rollback como aprobación. |
| Falla al COMMIT | Posible validación diferida. No registrar la migración o lote como exitoso antes de confirmarlo. |
| Red/IPv6/TLS | Verificar Connect, endpoint y modo; evaluar sesión IPv4. No comprar complementos ni desactivar TLS para resolverlo. |
| La semilla no alcanza conteos esperados | Revisar conflictos/estado inicial. DO NOTHING no restaura datos modificados; no limpiar datos a conservar. |
| La suite no muestra conteos | No hay evidencia suficiente. Revisar ejecutor o usar cliente autorizado; no reportar 69 aprobadas. |
| Eliminación Auth falla | Revisar FK, triggers y permisos del rol gestor en destino aislado; no borrar usuarios reales como experimento. |

Los fixtures representan condiciones a una fecha fija. No prueban sensores en vivo ni detección real de fugas.

## Criterios de aceptación futuros y evidencia pendiente

La base solo se considerará operativa cuando exista evidencia de:
1. Ocho tablas reales en el esquema correcto y ambas migraciones completadas.
2. Restricciones y triggers ejecutados con resultados de integridad verificables.
3. 60 + 9 comprobaciones ejecutadas, sin pérdida de casos ni omisiones ocultas.
4. Reversión de fixtures de pruebas y reproducibilidad; luego conteos de demo previstos.
5. Permisos/políticas aplicables comprobados con roles adecuados, además de pruebas administrativas.
6. Ausencia de exposición de secretos y datos privados.

Pendientes explícitos: todas las 69 pruebas PostgreSQL, permisos efectivos, Auth y eliminación/anonimización, Storage, RLS de negocio, operaciones de columnas y concurrencia multi-sesión. Pasar 69 pruebas estructurales no resuelve automáticamente estos últimos grupos. FastAPI sigue sin conexión externa.

## Fuentes y siguiente paso

Fuentes oficiales consultadas el 10 de diciembre de 2026: [precios](https://supabase.com/pricing), [conexiones](https://supabase.com/docs/guides/database/connecting-to-postgres), [claves](https://supabase.com/docs/guides/getting-started/api-keys), [roles](https://supabase.com/docs/guides/database/postgres/roles), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), [esquemas](https://supabase.com/docs/guides/api/using-custom-schemas), [Storage](https://supabase.com/docs/guides/storage/buckets/fundamentals) y [psql](https://www.postgresql.org/docs/current/app-psql.html). Revisar condiciones e interfaz al ejecutar; no se inspeccionó un panel autenticado ni una cuenta concreta.

La fase 02.3.1 termina aquí. Recomendación para 02.3.2: autorizar expresamente la creación manual de un proyecto gratuito aislado y la preparación/revisión de un ejecutor seguro para Supabase; después acordar la ejecución real con evidencia. No asumir permiso para instalar clientes, crear cuentas, tocar una base o conectar FastAPI. Si falta aislamiento, mantener ejecución pendiente y evaluar PostgreSQL local mínimo únicamente con autorización.

## Registro de cierre de fase 02.3.1

Creado este documento; modificados AGENTS.md, README.md, database/README.md, documentation/04_development_roadmap.md y documentation/07_codebase_guide.md. Git final: cinco archivos modificados y este documento nuevo. No existen diferencias en los seis SQL, frontend/backend, dependencias ni configuración de entorno.

Verificaciones realmente realizadas: Git inicial/final y commit ccd3b0c; lectura de fuentes SQL/documentación; consulta de fuentes oficiales; bloques Markdown y enlaces locales; diff --check; permanencia de 60 + 9 comprobaciones; exclusiones de Git y revisión de nombres/patrones comunes de secretos sin hallazgos. Esa revisión no es una auditoría exhaustiva. No se ejecutaron pruebas PostgreSQL, pruebas de aplicación o build en esta etapa documental.

Compatibilidad clasificada como razonada y pendiente de ejecución; no certificada. Siguen pendientes las 69 comprobaciones, el ejecutor remoto, la creación autorizada del entorno, permisos con roles reales, Auth, Storage y concurrencia.

Conviene registrar ahora este plan como un commit documental independiente en GitHub Desktop, antes de comenzar fase 02.3.2. Incluir solo los seis archivos anteriores. No se ejecutaron commits ni pushes.

Summary:
```text
docs: plan Supabase setup and isolated PostgreSQL validation
```

Description:
```text
Documenta la preparación de un proyecto gratuito aislado y revisa la compatibilidad del SQL existente.
Identifica los bloqueos del ejecutor psql y define guardas equivalentes para una validación futura.
Diferencia información pública, secretos y controles de seguridad pendientes.
Actualiza las guías y la hoja de ruta sin crear recursos externos ni ejecutar SQL.
```
