# Requisitos y criterios de aceptación

Los requisitos de negocio siguen pendientes tras la fase 01. Solo están implementados la base local, /health y su indicador de conexión.

| ID | Prioridad | Requisito y aceptación propuesta |
| --- | --- | --- |
| RF-01 | MVP | Dashboard muestra nivel %, caudal L/min, consumo m³, hora de lectura y distintivo SIMULADO. Un dato vencido no se presenta como actual. |
| RF-02 | MVP | Historial de hasta 24 h sintéticas con unidades y rango temporal. Datos vacíos o errores muestran un mensaje comprensible. |
| RF-03 | MVP | Un escenario con semilla fija produce las mismas lecturas para los mismos instantes; reinicio restaura el estado inicial. |
| RF-04 | MVP | Mapa inicia en San Pedro Sula, distingue puntos ficticios y conserva atribución. Si falla el proveedor, se puede consultar una lista de equipos e incidencias. |
| RF-05 | MVP | Crear incidencia con descripción de 10 a 1000 caracteres, coordenadas válidas y foto JPEG/PNG opcional de hasta 5 MB. Rechazar contenido inválido en servidor. |
| RF-06 | MVP | Ubicación seleccionable manualmente; GPS solo con permiso. Foto mediante archivo; cámara cuando el navegador lo permita. Denegar permisos no bloquea el formulario. |
| RF-07 | MVP | Operador cambia abierto → en atención → resuelto; queda registro del actor y hora. No se permite editar sin autorización. |
| RF-08 | MVP | Reglas generan nivel crítico, posible fuga y desconexión; muestran equipo, motivo, hora y estado. Una condición sostenida no duplica alertas activas. |
| RF-09 | MVP | Demo pública permite lectura sintética; cambios persistentes y cargas requieren sesión de operador. Un visitante no puede escribir mediante acceso directo a la API. |
| RF-10 | Prioritaria | Un marcador muestra identificación, nivel y última lectura de un equipo sintético en un teléfono validado; ficha alternativa si falla RA. |

## Reglas iniciales propuestas
Parámetros de demostración, no umbrales de ingeniería:
- Nivel crítico: menos de 20%; recuperación al alcanzar 25% para evitar oscilaciones.
- Posible fuga: caudal mayor de 15 L/min durante tres lecturas consecutivas en un escenario de demanda esperada baja. Muestra sospecha, no confirmación.
- Desconexión: más de 30 segundos sin lectura con intervalo nominal de 5 segundos.
- Consumo: sumar caudal por segundos transcurridos / 60 / 1000 para obtener m³. Rechazar intervalos negativos y no integrar huecos desconectados; mostrar consumo incompleto.
- Al recuperar condición normal, cerrar la alerta activa conservando historial. Fijar parámetros y casos límite mediante pruebas antes de implementar.

## Calidad y seguridad
- RNF-01: navegación y formulario utilizables a 360 px y escritorio, sin desplazamiento horizontal; controles con etiquetas, foco visible y alertas que no dependan solo del color.
- RNF-02: fechas almacenadas en UTC y presentadas en America/Tegucigalpa; unidades consistentes.
- RNF-03: errores de red, carga, vacío y falta de permisos tienen estados visibles.
- RNF-04: datos sintéticos y secretos fuera del repositorio; CORS explícito y mínimo privilegio.
- RNF-05: Windows 11 compatible; versiones y comandos reproducibles se fijarán en fase 01.
- RNF-06: pruebas de reglas, integración de consumo, validación y permisos; flujo completo de reporte y resolución antes de publicación.

## Demostración de aceptación
Cargar escenario normal, activar nivel crítico, fuga y desconexión; observar alertas e historial. Crear incidencia sintética en el mapa, adjuntar foto de prueba y resolverla como operador. Verificar rechazo de escritura anónima, permisos de cámara/GPS denegados y vista móvil. La RA es prioritaria y requiere aceptación específica en dispositivo real; evaluar alternativas gratuitas si AR.js es incompatible. No hay pruebas ejecutadas de estos flujos todavía.
