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
