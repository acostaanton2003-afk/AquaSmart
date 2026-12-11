# Instrucciones permanentes de AquaSmart

## Contexto y CRITERIO
Proyecto académico de Tecnologías Emergentes, CEUTEC Honduras. Prototipo de gestión hídrica para residenciales y condominios; presupuesto objetivo de software y alojamiento: cero. Priorizar simplicidad, evidencia, funcionalidad y presentación profesional. Cuestionar propuestas innecesarias, costosas o desproporcionadas y justificar alternativas. No incorporar servicios de pago sin autorización.

## Forma de trabajo
- Desarrollar incrementalmente y no avanzar a otra fase sin autorización expresa.
- Aplicar Clean Code y SOLID proporcionalmente; monolito modular, funciones pequeñas, nombres descriptivos, responsabilidades separadas y sin duplicación ni abstracciones innecesarias.
- Código y nombres técnicos en inglés; documentación y explicaciones en español.
- Documentar decisiones arquitectónicas y pruebas relevantes. No inventar resultados, métricas ni capacidades.
- Mantener compatibilidad con Windows 11. No crear carpetas vacías ni dependencias sin necesidad.
- Diferenciar funcionalidades reales, simuladas y pendientes. Infraestructura y sensores inicialmente simulados. No hay integración oficial con Aguas de San Pedro; toda referencia debe identificarse como simulación.
- Revisar Git y archivos existentes antes de editar; preservar trabajo ajeno.
- No ejecutar git commit, git push, git reset, git clean ni operaciones destructivas sin autorización.
- Proponer al cerrar cada fase un Summary y una Description exactos usando Conventional Commits.
- Informar archivos cambiados, decisiones, riesgos, verificaciones y estado final de Git.

## Seguridad
Repositorio público: nunca guardar o imprimir credenciales, tokens, contraseñas o claves privadas. No versionar .env reales. .env.example solo contiene referencias necesarias. Nunca exponer service_role ni secretos en frontend; cualquier variable VITE_ es pública. Datos sintéticos únicamente en demostraciones. Proteger fotos y ubicaciones reales, validar entradas y aplicar permisos mínimos. Informar inmediatamente cualquier hallazgo sensible sin reproducir su valor. .gitignore no sustituye la revisión de seguridad.

## Estado y fases
Fase 01 autorizada: entorno local, base FastAPI/React, salud, integración mínima y pruebas. No configurar servicios externos ni implementar negocio. Detenerse al completar esta fase; fase 02 requiere autorización. Las fases se describen en documentation/04_development_roadmap.md. La realidad aumentada es prioritaria y deberá funcionar realmente; evaluar alternativas gratuitas si AR.js falla. Mapas, reportes y fotografías también deberán funcionar realmente en sus fases. Docker queda pospuesto, no descartado.
