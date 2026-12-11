# Hoja de ruta
Cada fase requiere autorización antes de comenzar. No se fijan fechas sin conocer equipo, disponibilidad y entrega académica.

| Fase | Entregable | Criterio de cierre |
| --- | --- | --- |
| 00: planificación | Alcance, requisitos, arquitectura, seguridad e higiene del repositorio | Documentos revisados, enlaces y Git comprobados; sin aplicaciones |
| 01: entorno y estructura | Versiones compatibles, estructura mínima y herramientas de desarrollo | Frontend y backend mínimos ejecutables en Windows con instrucciones verificadas; lockfiles versionados |
| 01.1: organización y documentación | Formato legible del código y política de commits | Pruebas y build verificados; commit independiente recomendado |
| 02.1: diseño de datos | Modelo, diccionario, relaciones y seguridad conceptual | Documentación coherente y revisada; sin SQL ni configuración externa |
| 02.2: siguiente etapa de datos | Alcance de migraciones y pruebas de integridad por autorizar | No iniciada; requiere autorización específica |
| 02: datos y backend (continuación) | Migraciones, datos sintéticos, API y estrategia de acceso | Implementación y permisos en etapas posteriores autorizadas |
| 03: frontend | Dashboard adaptable e historial | Unidades, carga, vacío y errores verificables con datos de prueba |
| 04: mapa e incidencias | Mapa, fotos y seguimiento | Reportar y resolver incidencia; permisos y alternativa manual comprobados |
| 05: IoT simulado y alertas | Escenarios reproducibles y reglas | Casos normales, límites, desconexión y consumo probados |
| 06: RA | RA funcional prioritaria; alternativa gratuita si AR.js falla | Un marcador en teléfono acordado, con ficha alternativa y limitaciones documentadas |
| 07: anomalías | Evaluación de reglas y necesidad de ampliación | Reglas explicadas y ejemplos; ML solo mediante ampliación autorizada y evidencia de datos adecuados |
| 08: integración y seguridad | Flujo completo y revisión | Pruebas relevantes, ausencia de secretos, permisos y vista móvil verificados |
| 09: entrega | Docker opcional, demo HTTPS y documentación final | Enlace revisado, condiciones gratuitas confirmadas, ensayo y alternativa local disponibles |

## Dependencias y controles tempranos
En fase 01 acordar plazo, responsables, rúbrica y navegadores objetivo. Validar temprano la viabilidad del alojamiento sin publicar ni configurar servicios fuera de la fase autorizada. El backend precede la integración real del dashboard; pueden usarse datos de prueba claramente identificados. Seguridad y pruebas se aplican desde cada fase; la fase 08 consolida el trabajo.

El simulador completo pertenece a la fase 05; las fases 02–04 pueden usar fixtures sintéticos mínimos. No construir anticipadamente módulos de ML o RA. La RA fue aprobada como prioritaria; realizar su prueba técnica en la fase autorizada y evaluar alternativas gratuitas si AR.js falla.

## Cierre de fase 00
Preparados los documentos; no hay dependencias instaladas, servicios configurados ni funcionalidades implementadas. Siguiente recomendación: autorizar únicamente fase 01. Antes de avanzar, revisar el MVP propuesto y registrar cualquier ajuste de alcance.

Commit sugerido:
- Summary histórico sugerido: docs: define el alcance y la arquitectura inicial de AquaSmart
- Description: Documenta el MVP académico, requisitos, decisiones técnicas, fases y seguridad. Agrega instrucciones permanentes, reglas de exclusión y una plantilla de entorno sin credenciales. No implementa funcionalidades ni configura servicios.

## Cierre de fase 01
Base local, /health, conexión React, pruebas y build verificados. Fase 01 completada; fase 02 pendiente de autorización. Ver documentation/06_local_development.md y README.md para evidencia, versiones y comandos. El cierre de fase 00 anterior se conserva como registro histórico. No se han ejecutado commits ni pushes.


## Registro de Git y fase 01.1
Las fases 00 y 01 se consolidaron manualmente en 6b1b33d, con Summary feat: initialize AquaSmart project foundation. Los cierres anteriores describen el estado que existía en ese momento.

La fase 01.1 se registró en d4dce8f (chore: improve code readability and maintainability). Se cerró con cambios de organización y documentación sin funcionalidades nuevas.

## Cierre de fase 02.1
Diseño documental en [08_database_design.md](08_database_design.md): ocho entidades de dominio, relaciones, diccionario, ejemplos y permisos conceptuales. Guía del código y arquitectura actualizadas. No se crearon migraciones, tablas, servicios ni dependencias. El flujo GET /health no cambió. Fase 02.2 no iniciada y pendiente de autorización específica.

Recomendación: registrar ahora un commit documental independiente para esta etapa, antes de continuar.
