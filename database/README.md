# Base de datos de AquaSmart

Fase 03.1: se preparó [004_dashboard_reader.sql](supabase/004_dashboard_reader.sql), independiente y bloqueado, con rol NOLOGIN, columnas mínimas y políticas SELECT para la demo. No fue ejecutado. Las migraciones validadas y la carga de 76 registros no cambian. [Preparación manual y API](../documentation/10_monitoring_api.md).

## Estado y propósito

Cierre 02.3.2: el usuario confirmó manualmente migraciones, 69/69 comprobaciones, reversión de fixtures y carga persistente de 76 registros sintéticos en Supabase. **La evidencia remota fue proporcionada por el usuario; Codex no la obtuvo mediante conexión independiente.** El registro canónico con Run ID, controles reportados y límites está en [09_supabase_setup.md](../documentation/09_supabase_setup.md).

La demo ya contiene datos. Conservar bloqueos y no repetir instalación, suites o carga inicial sobre ella. Las suites exigen tablas vacías y ausencia de políticas de negocio; no eliminar datos ni debilitar guardas. Las consultas de lectura siguen requiriendo autorización específica si las ejecuta el agente.

Historial de preparación: en fase 02.2 se escribieron los scripts PostgreSQL 14+ sin ejecutarlos por falta de entorno local. Posteriormente el usuario los ejecutó mediante el bundle en Supabase SQL Editor; PostgreSQL 17.12 fue informado durante el preflight. No se instaló un servidor local ni herramientas globales.

Los inventarios reportados son ocho tablas con RLS, ocho funciones SECURITY INVOKER con search_path y trece triggers activos; corresponden a las fuentes locales. La validación estructural reportada no cubre todavía Auth, Storage, políticas de negocio, concurrencia ni conexión FastAPI. Las 15 pruebas locales del generador se ejecutan aparte de las 69 comprobaciones SQL manuales.

## Organización y orden

```text
database/
  README.md
  migrations/
    001_create_schema.sql
    002_integrity_rules.sql
  seeds/
    001_demo_data.sql
  tests/
    001_integrity.sql
    002_seed_reproducibility.sql
  supabase/
    001_auth_references.sql
    002_preflight.sql
    003_verify.sql
    generated/                 # derivados locales ignorados por Git
  tools/
    build_supabase_runner.mjs
    supabase-sql.mjs
    build_supabase_runner.test.mjs
```

| Archivo | Responsabilidad |
| --- | --- |
| migrations/001_create_schema.sql | Esquema, ocho tablas, PK/FK/CHECK/UNIQUE, índices, RLS habilitado y revocación de acceso público. |
| migrations/002_integrity_rules.sql | Triggers acotados para identidad, nivel por tipo de sensor, regla por sensor e historia atómica de incidencias. Sin SECURITY DEFINER ni motor de análisis. |
| seeds/001_demo_data.sql | Fixtures con UUID/fechas fijos; no genera usuarios ni fotos. Repetible sin UPDATE de datos existentes. |
| tests/001_integrity.sql | 60 comprobaciones positivas/negativas, transacción y ROLLBACK. |
| tests/002_seed_reproducibility.sql | 9 comprobaciones: base vacía y ocho conteos/huellas tras repetir semilla; ROLLBACK. |
| supabase/001_auth_references.sql | Adaptador futuro separado: FK a auth.users y revocación de permisos anon/authenticated. No ejecutar en PostgreSQL convencional ni antes de autorizar integración. |

Primero 001 de migraciones y luego 002; una sola aplicación por base. No se utiliza CREATE IF NOT EXISTS para ocultar esquemas parciales. Las migraciones son transaccionales y fallan ante inconsistencias. Las semillas se ejecutan después de ambas migraciones. Las pruebas se ejecutan en una base aislada vacía con esas migraciones, sin cargar semillas persistentemente antes de probar.

## Comprender las tablas

residentials → sectors → tanks → sensors → sensor_readings representan dónde está el equipo y qué midió. incidents enlaza sector y tanque opcional; incident_events conserva sus transiciones. alerts referencia un sensor y, salvo desconexión, una lectura del mismo sensor. El diccionario completo y diagrama están en [08_database_design.md](../documentation/08_database_design.md); esta guía explica cómo se materializa, sin repetir todos los campos.

Las claves compuestas tanks(id, sector_id) y sensor_readings(id, sensor_id) permiten impedir asociaciones cruzadas con FK convencionales, sin un trigger que consulte esas relaciones. Los UNIQUE adicionales están justificados por esa integridad.

## Decisiones y cambios respecto al diseño 02.1

1. Un esquema propio aquasmart evita mezclar tablas de dominio con public/auth/storage. No se expone a una Data API en esta etapa.
2. incidents.source agrega user_report (predeterminado) y demo_seed. Los fixtures usan demo_seed con reporter_id/actor_id nulos. No simulan usuarios reales ni crean auth.users. Una incidencia user_report nueva requiere reporter_id; la verificación de identidad/autorización queda pendiente.
3. En PostgreSQL general, reporter_id/actor_id son UUID preparados, **sin FK de identidad todavía**. El adaptador separado agrega referencias Auth con ON DELETE SET NULL. Por tanto no afirmar que el esquema general verifica la existencia de una cuenta.
4. La asociación de residencial/sector/tanque/sensor es inmutable desde su creación, incluso antes de historia. Es más sencilla y segura que permitir reasignaciones condicionales con concurrencia. Corregir un catálogo inicial requiere una migración explícita revisada.
5. Solo INSERT de lecturas; no UPDATE/DELETE de historia. Eventos tampoco se editan/eliminan, salvo anonimización de actor no nulo a NULL para la futura FK Auth. Autor de incidencia puede anonimizarse pero no reasignarse. Esto no autentica por sí solo a quien ejecuta SQL: no hay permisos de escritura para clientes.
6. La integridad entre estado e historia requiere triggers. No se introdujeron procedimientos de negocio, extensiones ni tablas auxiliares permanentes.

### Atomicidad del historial
INSERT de incidencia abierta crea automáticamente su evento 1. INSERT del siguiente evento bloquea la fila de incidencia, valida secuencia/estado/fecha y, después de insertarlo, actualiza incidents.status. Todo ocurre en la misma transacción; si falla el evento o la actualización, se revierte la operación.

Un constraint trigger diferido comprueba que el estado final coincide con el último evento y que existe historia. Un UPDATE aislado de status falla al COMMIT (o al ejecutar SET CONSTRAINTS ALL IMMEDIATE). Por ello una transacción no se considera aprobada hasta confirmar COMMIT. Reglas de secuencia, UNIQUE y bloqueo serializan eventos de una incidencia; las pruebas multi-sesión de concurrencia siguen pendientes.

No insertar manualmente el evento inicial después de crear una incidencia: ya lo crea el trigger. Para transiciones futuras, el backend deberá verificar usuario/rol y escribir el evento, en vez de actualizar el estado directamente. No hay endpoint implementado para esto.

## Datos de demostración

| Tabla | Registros esperados |
| --- | ---: |
| residentials | 1 |
| sectors | 3 |
| tanks | 3 |
| sensors | 9 |
| sensor_readings | 48 |
| incidents | 3 |
| incident_events | 6 |
| alerts | 3 |

Son las cantidades previstas por las fuentes locales y coinciden con los conteos finales proporcionados por el usuario; suman 76. La procedencia y evidencia remota están centralizadas en la guía de cierre enlazada arriba. Cada tanque tiene nivel, caudal de entrada y caudal de salida. Ocho sensores tienen seis muestras a intervalos de cinco segundos; el sensor de salida del tercer tanque no tiene recepción. Las incidencias terminan en open, in_progress y resolved. Hay alertas de nivel critical, posible fuga warning y desconexión warning.

Las alertas son fixtures precalculados con evidencia, no resultado de un motor implementado. Se evalúan conceptualmente en 2026-12-10T18:00:27Z. Las fechas históricas no representan conectividad actual. No hay fotos: las referencias y metadatos son NULL. Los códigos tank-demo-01 a tank-demo-03 identifican tanques, pero no existen marcadores/experiencias RA implementados.

Para agregar un fixture, utilizar UUID fijo sin colisiones, coordenadas sintéticas y referencias existentes. Conservar orden padre-hijo y origen demo_seed para incidencias. Agregar la incidencia abierta, luego eventos 2/3 si corresponde. Usar WHERE NOT EXISTS por id al repetir eventos para no ejecutar nuevamente su validación de secuencia. Actualizar conteos de las pruebas y documentación.

ON CONFLICT(id) DO NOTHING no corrige una fila editada ni constituye una migración de datos. No usar las semillas para sobrescribir trabajo existente. La prueba de reproducibilidad compara conteos y huellas de las ocho tablas al aplicarlas dos veces sobre un esquema vacío.

## Ejecución futura en Windows

Esta sección corresponde exclusivamente al entorno local original. Para la alternativa administrada, seguir el plan enlazado arriba; estos comandos no se deben redirigir a Supabase sin un ejecutor revisado y aislamiento autorizado.

Solo cuando haya PostgreSQL local instalado y una base de pruebas aislada autorizada. No apuntar a producción, un proyecto remoto o una base con datos ajenos. Los comandos siguientes son instrucciones, no fueron ejecutados en esta fase. No contienen contraseñas; -W solicita la contraseña por entrada interactiva.

Desde la raíz del repositorio, con psql.exe disponible en PATH (o sustituir por su ruta instalada):
```powershell
# aquasmart_test debe existir y estar autorizada; no se crea automáticamente.
psql.exe -X -h 127.0.0.1 -p 5432 -U postgres -W -d aquasmart_test -v ON_ERROR_STOP=1 -f database/migrations/001_create_schema.sql
psql.exe -X -h 127.0.0.1 -p 5432 -U postgres -W -d aquasmart_test -v ON_ERROR_STOP=1 -f database/migrations/002_integrity_rules.sql
```
Ejecutar como propietario del esquema de pruebas, porque RLS no tiene políticas de aplicación. No usar credenciales del propietario en frontend o backend.

Para pruebas, mantener las tablas vacías: cada prueba carga sus propios datos dentro de una transacción y hace ROLLBACK.
```powershell
psql.exe -X -h 127.0.0.1 -p 5432 -U postgres -W -d aquasmart_test -v ON_ERROR_STOP=1 -v aquasmart_test_authorized=true -f database/tests/001_integrity.sql
psql.exe -X -h 127.0.0.1 -p 5432 -U postgres -W -d aquasmart_test -v ON_ERROR_STOP=1 -v aquasmart_test_authorized=true -f database/tests/002_seed_reproducibility.sql
```
Los scripts comprueban nombre exacto aquasmart_test, confirmación explícita y esquema vacío. Cada error inesperado aborta mediante ON_ERROR_STOP; al cerrar la conexión se revierte la transacción fallida. Ninguna prueba borra el esquema. Verificar código de salida y passed_checks: 60 y 9 respectivamente. No confundir pruebas preparadas con aprobadas.

Después de probar, solo si se quiere poblar persistentemente esa misma base de demo aislada:
```powershell
psql.exe -X -h 127.0.0.1 -p 5432 -U postgres -W -d aquasmart_test -v ON_ERROR_STOP=1 --single-transaction -f database/seeds/001_demo_data.sql
```
El seed no contiene COMMIT para poder incluirse en pruebas con ROLLBACK; su ejecución persistente debe usar --single-transaction. No volver a ejecutar pruebas sobre datos persistentes: requieren una base vacía separada. No se proporciona ningún comando automático destructivo de limpieza.

## Consultas de lectura educativas

Ejecutar como propietario en la base de demo autorizada; permisos de aplicación todavía no existen.
```sql
SELECT r.name AS residential, s.name AS sector, t.name AS tank, t.capacity_m3
FROM aquasmart.residentials r
JOIN aquasmart.sectors s ON s.residential_id = r.id
JOIN aquasmart.tanks t ON t.sector_id = s.id
ORDER BY s.name, t.name;

SELECT s.name, s.measurement_kind, s.flow_role, r.value, r.measured_at
FROM aquasmart.sensors s
JOIN aquasmart.sensor_readings r ON r.sensor_id = s.id
ORDER BY s.id, r.measured_at;

SELECT i.description, i.status, e.sequence_number, e.from_status, e.to_status
FROM aquasmart.incidents i
JOIN aquasmart.incident_events e ON e.incident_id = i.id
ORDER BY i.id, e.sequence_number;

SELECT a.rule_code, a.severity, s.name, a.evidence
FROM aquasmart.alerts a
JOIN aquasmart.sensors s ON s.id = a.sensor_id
WHERE a.closed_at IS NULL;
```

### Consumo futuro
No sumar valores L/min directamente. Para cada sensor outlet ordenar por measured_at y usar la muestra inicial de cada tramo: volumen_m3 = caudal_lpm × segundos_transcurridos / 60 / 1000. Ejemplo: 12 L/min durante 5 s produce 1 L, equivalente a 0.001 m³. Si cambia el caudal, esta aproximación por tramos debe explicarse. Intervalos irregulares usan su duración real; huecos mayores de 10 s se excluyen y el total se marca incompleto. No sumar entrada y salida; desconexión usa received_at real, no el reloj sintético. No se implementó este cálculo ni un motor de anomalías.

## Seguridad: alcance exacto

- En scripts: esquema propio, RLS en ocho tablas sin políticas permisivas, revocación PUBLIC en esquema/tablas/funciones, funciones SECURITY INVOKER con search_path fijo y sin extensiones. Protección estructural mediante constraints/triggers.
- Preparado: UUID de autor/actor, rutas privadas validadas y adaptador Auth separado. Los roles no reciben grants automáticamente.
- Pendiente: conectar FastAPI con un rol dedicado, integrar Auth, verificar tokens, roles operator/simulator, políticas RLS de negocio, pruebas de acceso con identidades reales, exposición pública sanitizada, bucket privado, bytes/MIME, EXIF, retención y URLs firmadas. No exponer aquasmart mediante Data API ni usar postgres como identidad permanente de aplicación.
- RLS no limita al propietario/superusuario por defecto. Un administrador puede alterar triggers o truncar tablas; no usar esa identidad como acceso ordinario de aplicación.
- Una ruta validada no demuestra que exista un archivo ni que sea seguro. Una FK no elimina objetos Storage.
- La anonimización de autor/actor se permite estructuralmente para SET NULL; limitar quién puede solicitarla sigue siendo responsabilidad de permisos/operaciones de integración.
- El UUID de autor/actor en PostgreSQL general no tiene FK a identidad hasta aplicar el adaptador autorizado. Nunca guardar contraseñas ni claves.

## Modificar el modelo

Leer primero el diccionario y 001; luego 002 para reglas entre filas. No editar una migración ya aplicada: agregar 003_nombre_descriptivo.sql, con BEGIN/COMMIT, estrategia conservadora y pruebas de rechazo/aceptación. Nunca desactivar constraints o triggers para hacer pasar semillas. No agregar SQL Auth al esquema general.

Actualizar diseño, guía del código y esta documentación con cada cambio. Antes de recomendar commit, revisar Git y secretos. No ejecutar operaciones remotas sin autorización específica y comprobación de destino. La siguiente conexión de solo lectura está propuesta en arquitectura, sin implementar. Las migraciones validadas no se editan: cualquier ampliación de rol/políticas requiere una nueva migración autorizada.

## Evidencia actual e historial

El resultado vigente es el cierre manual proporcionado por el usuario y registrado en 09_supabase_setup.md. En fase 02.2 solo se hizo revisión estática y la ejecución SQL estaba pendiente; ese estado histórico se conserva a continuación, no describe el estado posterior al cierre 02.3.2.

## Cierre y commit de fase 02.2

Git inicial limpio; fase 02.1 confirmada en 54aae06 (docs: design the AquaSmart relational data model). Al cerrar hay seis archivos existentes modificados: AGENTS.md, README.md, documentación 03/04/07/08; además de los siete archivos nuevos de database/ descritos arriba. Incluir exclusivamente esos trece archivos en el commit manual.

Verificaciones realmente ejecutadas: inspección del entorno, revisión estática léxica de seis archivos SQL (comillas/bloques/paréntesis), presencia de ocho tablas y 69 llamadas de comprobación, enlaces locales, exclusiones de Git y patrones comunes de secretos sin hallazgos. La revisión léxica no es un parser SQL ni valida semántica PostgreSQL. No hubo cambios de dependencias o configuración frontend/backend. Las pruebas de aplicación y build no se repitieron porque no se modificó ese código.

Estado histórico al cerrar 02.2: las 69 comprobaciones y la aplicación de migraciones/semillas estaban pendientes; la validación posterior 02.3.2 fue reportada por el usuario y está registrada arriba. Concurrencia e integración de identidad/roles/Storage siguen pendientes.

Conviene realizar ahora un commit pequeño e independiente, registrando explícitamente esta limitación. El usuario lo hará en GitHub Desktop; no se ejecutaron commits ni pushes.

Summary:
```text
feat: add PostgreSQL schema and synthetic demo fixtures
```

Description:
```text
Agrega las ocho tablas, restricciones e historial atómico de incidencias.
Incluye datos sintéticos reproducibles y 69 comprobaciones SQL con rollback.
Separa el adaptador futuro de Auth y documenta los controles y límites de seguridad.
Actualiza las guías de la fase 02.2; la ejecución real en PostgreSQL queda pendiente por falta de entorno local.
```

Recomendación para fase 02.3: definir y autorizar primero un entorno PostgreSQL aislado, ejecutar y corregir las migraciones/pruebas reales, y acordar el alcance de integración antes de conectar FastAPI o configurar Supabase. No se solicita ni se asume instalación global en esta etapa. Detenerse y esperar autorización.
