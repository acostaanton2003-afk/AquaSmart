# Alcance del proyecto
Fecha de planificación: 10 de diciembre de 2026. Fase 00.

## Problema y usuarios
Una administración residencial necesita consultar el estado del agua y organizar reportes. El prototipo mostrará ese flujo con información sintética, sin validar ahorros, precisión de detección ni impacto operativo real. Roles previstos: visitante de lectura y operador autorizado para modificar incidencias.

## MVP recomendado
- Una residencial ficticia situada de forma ilustrativa en San Pedro Sula; un tanque y tres puntos de medición.
- Nivel porcentual, caudal en L/min, consumo en m³ e historial de hasta 24 horas sintéticas. El volumen se deriva del caudal integrado en el tiempo; no confundir caudal con consumo.
- Simulación reproducible de operación normal, nivel crítico, posible fuga y sensor desconectado.
- Dashboard adaptable, mapa con atribución y ubicación manual como alternativa a geolocalización.
- Reporte con descripción, punto en mapa y una fotografía opcional; estados abierto, en atención y resuelto.
- Alertas por reglas documentadas y evidencia visible.
- Enlace público HTTPS al terminar; lectura pública de datos sintéticos y escritura restringida. Alternativa sin servicios disponibles: demo local y frontend de solo lectura con datos precargados, indicando expresamente su alcance.

## Extensiones y exclusiones
Decisión aprobada en fase 01: realidad aumentada funcional prioritaria, inicialmente con un marcador y un equipo. Validar compatibilidad en la fase autorizada; si AR.js falla, evaluar alternativas gratuitas. Una ficha convencional puede ser respaldo, pero no cumple el requisito de RA. Reportes, fotos y mapa también deben funcionar realmente; solo sensores e infraestructura serán simulados.
Fuera del MVP: machine learning, sensores físicos, control de válvulas, facturación, pagos, microservicios, notificaciones SMS, múltiples residenciales y cualquier integración real con proveedores de agua.

## Riesgos y mitigaciones
| Riesgo | Consecuencia | Mitigación |
| --- | --- | --- |
| Demasiadas tecnologías | Retraso y fragmentación | Entregar primero un flujo vertical mínimo |
| Hosting gratuito y cuotas | Suspensión o demo inaccesible | Verificar condiciones antes de desplegar y conservar demo local |
| Servidor sin proceso persistente | Simulación detenida | Simulación por solicitud o script local; sin tareas infinitas en funciones |
| Cámara, GPS y RA | Permisos denegados o incompatibilidad | HTTPS, carga de archivo, ubicación manual y ficha alternativa |
| Fotos y mapa | Privacidad, almacenamiento y transferencia | Datos sintéticos, límites de tamaño y retención |
| Anomalías sintéticas | Conclusiones engañosas | Reglas explicables, sin afirmar detección real de fugas |
| Equipo y plazo no definidos | Estimación poco fiable | Acordar responsables, fecha de entrega y rúbrica en fase 01 |

## Costo
Objetivo cero, condicionado a cuotas, disponibilidad y términos de proveedores. No se promete gratuidad permanente. No contratar dominio, planes ni servicios pagados. Sin hardware obligatorio. Consultar fuentes y decisiones en 03_architecture.md.
