# Entorno local y cierre de fase 01

## Estado inicial
Solo README.md estaba rastreado por Git, con commit c65da7e (Initial commit). README modificado y AGENTS.md, .gitignore, .env.example y documentation/ sin seguimiento: fase 00 presente en disco, pero sin commit. Se preservó ese trabajo. No se realizaron commits ni pushes.

## Estructura incorporada
- backend/app/main.py y __init__.py: aplicación y contrato tipado de salud.
- backend/tests/test_health.py y pytest.ini: salud y CORS permitido/rechazado.
- backend/requirements-dev.txt: todas las dependencias directas y transitivas fijadas mediante pip freeze; incluye herramientas de desarrollo. No es una instalación mínima de producción.
- backend/.venv/: entorno aislado, excluido de Git.
- frontend/: configuración Vite/TypeScript, HTML, React, CSS, cliente HTTP, pruebas unitarias e integración.
- frontend/package-lock.json: resolución exacta para npm ci.
- frontend/.env.local: configuración local sin secretos y excluida de Git.

## Dependencias directas
| Paquete | Versión | Propósito |
| --- | --- | --- |
| FastAPI | 0.167.0 | API y validación |
| Uvicorn | 0.56.0 | Servidor ASGI |
| Pytest | 9.2.0 | Pruebas backend |
| HTTPX | 0.29.0 | TestClient de FastAPI |
| React / React DOM | 19.3.1 | Interfaz |
| Vite | 8.4.2 | Desarrollo y build |
| TypeScript | 7.0.2 | Comprobación estática |
| Plugin React Vite | 6.3.1 | Transformación React |
| Vitest | 5.1.2 | Pruebas frontend |
| Testing Library React | 16.3.3 | Renderizado e interacción en pruebas |
| jsdom | 26.1.0 | DOM de pruebas compatible con Node instalado |
| Tipos React / React DOM | 19.3.3 / 19.3.0 | Tipado |

Se inicializó manualmente una base React/TypeScript/Vite mínima, evitando assets, ejemplos y herramientas adicionales de una plantilla. Solo dependencias locales. Las dependencias transitivas están fijadas en los archivos de resolución; no se agregaron servicios de telemetría ni conexiones externas a la aplicación.

## Compatibilidad y decisiones
Python 3.13.7 existente se invoca por ruta completa porque no está en PATH. Node 24.13.0 satisface las herramientas instaladas y fue usado para pruebas/build. npm indicó versiones distintas según el entorno de ejecución (11.6.2 restringido; 11.10.0 fuera del sandbox). Git: 2.53.0.windows.1. No se alteró el sistema.

jsdom más reciente exigía Node superior; se sustituyó por 26.1.0. No se actualizó Node. No se adoptaron bibliotecas UI, cliente HTTP adicional, framework de configuración ni dotenv de Python: esta base no los necesita.

Arquitectura aprobada conservada: frontend separado y un backend modular único. No hay módulos vacíos de negocio. RA pasa de extensión opcional a funcionalidad prioritaria por decisión del usuario, con implementación posterior; AR.js no se instaló. Docker permanece pospuesto hasta despliegue.

## Evidencia real
- Uvicorn inició en 127.0.0.1:8000; GET /health devolvió HTTP 200 y {"status":"ok"}.
- Vite inició en 127.0.0.1:5173.
- Pytest: 3 aprobadas; pip check sin requisitos incompatibles.
- Vitest: 3 pruebas unitarias y 1 integración aprobadas. Integración renderiza App en jsdom y consulta API real sin reemplazar fetch.
- Build: TypeScript y Vite terminaron correctamente; salida dist generada e ignorada.
- npm informó cero vulnerabilidades al instalar.
- No hubo revisión visual en un navegador real: runtime integrado falló por módulo kernel.js ausente. La integración en jsdom no sustituye la revisión visual móvil.
- Advertencia de Starlette sobre futura migración del TestClient desde HTTPX; advertencia transitiva whatwg-encoding con jsdom. No ocultan fallos de pruebas.

Comandos exactos y configuración en README.md. Los servidores son locales, no un despliegue público.

## Pendientes y limitaciones
La salud solo verifica API; no demuestra base de datos ni servicios de negocio. No hay dashboard, mapas, reportes, fotos o RA implementados. No se fijaron fechas, responsables ni rúbrica porque no fueron proporcionados. La revisión visual y compatibilidad móvil quedan pendientes, especialmente para RA. Antes de publicar se requerirá la fase de seguridad y validación del alojamiento.

## Cierre de fase 01.1: organización, legibilidad y documentación

### Alcance y estado inicial
Git limpio al comenzar la etapa. Se confirmó 6b1b33d, feat: initialize AquaSmart project foundation, como consolidación de fases 00 y 01. Al revisar los pendientes de cierre había únicamente los diez archivos esperados de esta etapa. No hubo cambios inesperados. Esta fase no agrega funcionalidades ni altera la arquitectura.

### Archivos del próximo commit
Diez archivos modificados y una guía nueva:
- AGENTS.md: política de commits y obligación de actualizar la guía al finalizar cada fase.
- README.md: estado de Git, ruta genérica de Python, copia de entorno sin sobrescritura y enlace a la guía.
- documentation/04_development_roadmap.md: etapa 01.1 y consolidación anterior.
- documentation/06_local_development.md: este informe y resultados reales.
- documentation/07_codebase_guide.md (nuevo): estructura, responsabilidades, entradas, configuración, pruebas, conceptos, diagrama Mermaid, orientación para modificar y revisión visual manual.
- frontend/src/App.tsx, frontend/src/main.tsx, frontend/src/api/health.ts, frontend/src/App.test.tsx, frontend/src/App.integration.test.tsx y frontend/src/styles.css: formato legible, sin cambios de comportamiento.

No se modificaron backend, dependencias, lockfiles ni servicios externos.

### Verificaciones finales repetidas
| Grupo | Resultado |
| --- | --- |
| Backend: salud y dos pruebas CORS | 3 aprobadas |
| Frontend unitario: conexión, fallo/reintento y respuesta inválida | 3 aprobadas |
| Integración: App contra GET /health real, sin reemplazar fetch | 1 aprobada |
| Omitidas | 0 |
| Total de pruebas únicas aprobadas | 7 |
| TypeScript y build de Vite | Correctos |
| pip check | Sin requisitos incompatibles |

Se reutilizó el backend local ya iniciado después de verificar que /health respondía correctamente. No se detuvo ese proceso preexistente. No se perdió ninguna prueba durante el formato: permanecen las tres del backend y cuatro del frontend (tres unitarias más una integración). La prueba de integración usa jsdom y red real, no un navegador visual.

Comandos ejecutados desde backend/:
```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Desde frontend/, con backend iniciado:
```powershell
$env:VITE_LIVE_TEST = 'true'
$env:VITE_API_BASE_URL = 'http://127.0.0.1:8000'
npm.cmd test -- src/App.test.tsx
npm.cmd test -- src/App.integration.test.tsx
Remove-Item Env:VITE_LIVE_TEST
npm.cmd run build
```
La verificación se ejecutó en procesos hijos con estas variables, sin cambiar permanentemente el entorno del usuario. Los dos comandos Vitest abarcan todos los archivos de pruebas actuales y no cuentan una prueba dos veces.

### Revisión, seguridad y limitaciones
- La guía no existía: se creó y se enlazó desde README. AGENTS.md ahora exige mantenerla actualizada al cerrar cada fase.
- Revisión visual manual pendiente. Pasos concretos en [la guía](07_codebase_guide.md#revisión-visual-manual-en-navegador): estado conectado, solicitud real y consola, desconexión/reintento, teclado y vista a 360 px.
- git diff --check sin errores. Enlaces locales válidos.
- Revisión de nombres y patrones comunes de secretos en archivos rastreados y nuevos candidatos: cero hallazgos. No equivale a una auditoría exhaustiva.
- .env.local, .venv, node_modules y dist siguen excluidos.
- Advertencia conocida de Starlette sobre HTTPX en TestClient; no impidió las tres pruebas.
- Durante el formato inicial hubo un error en selectores CSS, corregido antes del build final. Los assets finales conservan los nombres index-ChBqm0si.css e index-BFtz8OAG.js.
- No se instalaron dependencias ni se implementaron funcionalidades adicionales.

### Commit independiente recomendado
Conviene registrar ahora los once archivos anteriores en GitHub Desktop, antes de avanzar a otra fase. El usuario realiza el commit manualmente; no se ejecutaron commits ni pushes.

Summary:
```text
chore: improve project readability and commit documentation
```

Description:
```text
Incorpora la política permanente de commits y documenta la consolidación de las fases 00 y 01.
Mejora el formato del frontend sin cambiar su comportamiento.
Agrega la guía de comprensión del código y exige mantenerla actualizada.
Documenta la revisión visual manual y verifica las siete pruebas y el build.
```

Fase 01.1 completada; esperar autorización para fase 02.
