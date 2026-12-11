# AquaSmart

Prototipo académico de gestión inteligente del recurso hídrico de Tecnologías Emergentes, CEUTEC Honduras, para una residencial ficticia en San Pedro Sula. Presupuesto objetivo: cero.

## Alcance y estado
La aplicación incluye FastAPI GET /health y React/TypeScript/Vite con indicador de conexión. La validación PostgreSQL en Supabase y la carga de 76 registros sintéticos se cerraron con resultados proporcionados por el usuario: migraciones aplicadas, 60 pruebas de integridad y 9 de reproducibilidad aprobadas. Codex no obtuvo esta evidencia mediante una conexión independiente.

El registro completo, Run ID, inventario y límites están en [cierre de validación](documentation/09_supabase_setup.md). Las 15 pruebas locales del generador se distinguen de las 69 comprobaciones manuales en Supabase. La fase 03.1 implementa localmente el conector PostgreSQL y API de lectura protegida; la conexión real y el SQL del rol permanecen pendientes de autorización y ejecución. Auth, Storage y concurrencia siguen pendientes.

Pendientes: dashboard, mapa interactivo, reportes y fotografías funcionales, sensores e infraestructura simulados, alertas por reglas explicables y realidad aumentada funcional prioritaria. No se presenta un modelo de ML entrenado. No hay integración oficial con Aguas de San Pedro ni control de equipos reales.

## Herramientas verificadas en Windows
Python 3.13.7, Node.js 24.13.0 y Git 2.53.0.windows.1. npm informó 11.6.2 en el entorno restringido y 11.10.0 al instalar fuera de él. No se actualizaron herramientas globales ni PATH. Las versiones exactas de paquetes están en frontend/package.json, frontend/package-lock.json y backend/requirements-dev.txt.

Python ya existía en %LOCALAPPDATA%\Programs\Python\Python313\python.exe, aunque no estaba en PATH. Los comandos siguientes se ejecutan desde la raíz del repositorio en PowerShell; en otra computadora sustituir la ruta por su Python 3.13 instalado.

## Instalación reproducible
```powershell
& "$env:LOCALAPPDATA\Programs\Python\Python313\python.exe" -m venv backend/.venv
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
Set-Location frontend
npm.cmd ci
Set-Location ..
if (-not (Test-Path frontend/.env.local)) {
  Copy-Item .env.example frontend/.env.local
}
```

Copiar la plantilla solo si frontend/.env.local no existe; preservar configuración local propia. El archivo generado se excluye de Git. VITE_API_BASE_URL es público y solo configura la URL del backend. Reiniciar Vite tras modificarlo. No se requiere activar .venv ni cambiar la política de ejecución de PowerShell.

## Ejecución
Terminal 1, desde la raíz:
```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Terminal 2, desde la raíz:
```powershell
Set-Location frontend
npm.cmd run dev
```

Abrir http://127.0.0.1:5173. El indicador consulta http://127.0.0.1:8000/health y permite reintentar. Si no hay respuesta en cinco segundos, muestra indisponibilidad. Detener cada servidor con Ctrl+C. Vite exige el puerto 5173 para no desviarse de los orígenes CORS autorizados: http://127.0.0.1:5173 y http://localhost:5173. CORS permite GET y el header Authorization desde los dos orígenes locales, sin cookies de credenciales.

Comprobación independiente:
```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```
Respuesta esperada: status = ok. Este endpoint comprueba el proceso API, no servicios externos.

## Pruebas y build
Desde la raíz:
```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
Set-Location ../frontend
npm.cmd test
npm.cmd run build
```

La prueba de integración real requiere ambos servidores iniciados y frontend/.env.local configurado:
```powershell
# Desde frontend/
$env:VITE_LIVE_TEST = 'true'
npm.cmd test
Remove-Item Env:VITE_LIVE_TEST
```
Sin esa variable, la prueba de integración se omite y las tres pruebas unitarias no requieren servidor. No confundir las pruebas con fetch simulado con la integración real.

Verificación de fase 01: backend 3 pruebas aprobadas; frontend 4 aprobadas con integración real; build correcto; pip check correcto; npm audit durante instalación sin vulnerabilidades reportadas. No hubo inspección visual: el runtime del navegador integrado falló al iniciar. Starlette advierte sobre el cliente HTTPX de pruebas; jsdom 26.1.0 evita incompatibilidad con Node instalado, aunque una dependencia transitiva avisa de obsolescencia. No bloquean estas verificaciones.

## Documentación
- [Alcance](documentation/01_project_scope.md)
- [Requisitos](documentation/02_requirements.md)
- [Arquitectura](documentation/03_architecture.md)
- [Hoja de ruta](documentation/04_development_roadmap.md)
- [Seguridad](documentation/05_security_guidelines.md)
- [Entorno y verificación de fase 01](documentation/06_local_development.md)
- [Guía de comprensión del código y revisión visual manual](documentation/07_codebase_guide.md)
- [Diseño del modelo de datos — fase 02.1](documentation/08_database_design.md)
- [SQL, semillas y pruebas de integridad — fase 02.2](database/README.md)
- [Cierre de validación PostgreSQL, evidencia y ejecutor — fase 02.3.2](documentation/09_supabase_setup.md)
- [API de monitoreo, configuración privada y pasos manuales — fase 03.1](documentation/10_monitoring_api.md)
- [Reglas permanentes](AGENTS.md)

Ejecutor registrado en 7375f93. Fase 02.3.2 cerrada con validación/carga manuales reportadas por el usuario. Las fuentes SQL y confirmaciones locales permanecen intactas y bloqueadas. La demo ya contiene datos: no repetir instaladores, pruebas o carga inicial ni borrar datos para superar guardas.

Fase 03.1 preparada localmente: [API de monitoreo y preparación manual](documentation/10_monitoring_api.md). Incluye Psycopg 3, respuestas tipadas, consultas parametrizadas y pruebas sin Supabase. El SQL independiente del rol está bloqueado y la conexión deshabilitada por defecto. No se implementó el dashboard ni se realizaron operaciones remotas.

## Trabajo con Git
Antes y después de cada etapa, revisar el estado de Git. Al cerrar una etapa verificada, registrar sus cambios antes de acumular otra fase. El usuario realiza los commits manualmente en GitHub Desktop; el agente no ejecuta commits ni pushes automáticamente.

Cada recomendación incluye el alcance, un Summary exacto en inglés con Conventional Commits y una Description exacta en español, tras revisar archivos sensibles. Ver la política completa en AGENTS.md.

## Fase 01.1
Organización y legibilidad del frontend, actualización del estado de Git y política permanente de commits. Sin cambios de comportamiento ni dependencias nuevas. El informe y las verificaciones se registran en [Entorno local](documentation/06_local_development.md).
