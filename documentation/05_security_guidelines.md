# Guía de seguridad

## Repositorio público
Nunca versionar secretos, .env reales, dumps con datos personales ni fotografías identificables. .env.example solo contiene referencias indispensables. Revisar diffs antes de compartir; .gitignore no elimina archivos ya rastreados. No imprimir valores secretos en terminal, logs o informes. Si se descubre una credencial, informar sin reproducirla, revocarla/rotarla y coordinar limpieza del historial con autorización; borrar el archivo por sí solo no la invalida.

## Identidad y autorización
Usar lectura pública solo para datos sintéticos destinados a demostración. Exigir sesión de operador para crear/cambiar datos persistentes o subir archivos. Verificar tokens y permisos en servidor; ocultar botones no protege una API. Aplicar RLS y políticas de Storage con mínimo privilegio cuando se configure Supabase. Probar acceso anónimo y entre usuarios. service_role y credenciales de base de datos nunca en navegador ni variables VITE_. Las claves públicas no sustituyen políticas de autorización.

## Entradas y archivos
Validar tipos, longitudes, coordenadas, fechas, unidades y transiciones de estado en servidor. Usar consultas parametrizadas y escapar texto; no insertar HTML de usuarios. Aceptar únicamente JPEG/PNG de hasta 5 MB y verificar contenido real, no solo extensión o MIME declarado. Renombrar con identificadores generados y retirar metadatos EXIF antes de almacenar. Compensar cargas fallidas y borrar archivos huérfanos.

Fotos en bucket privado; URLs firmadas de duración corta emitidas tras autorización. Para la demo, usar imágenes y ubicaciones sintéticas. Definir retención breve para pruebas y limpieza al terminar la exposición. No introducir residentes ni datos personales del equipo.

## Navegador, API y operación
HTTPS para despliegue y permisos del navegador; solicitar cámara/GPS solo tras acción explícita y ofrecer archivo/ubicación manual. CORS restringido a orígenes previstos; CORS no sustituye autenticación. Límites de solicitudes y carga antes de abrir escritura al público. Respuestas de error sin stack traces ni credenciales. No registrar tokens, contenido de fotos o posiciones reales.

Secretos por configuración local o panel del proveedor, separados de código. Fijar versiones y revisar vulnerabilidades al incorporar dependencias. No habilitar servicios pagados ni upgrades automáticos sin autorización.

## Verificación antes de publicar
Revisar archivos rastreados y diff sin mostrar secretos; comprobar permisos de lectura/escritura, bucket privado, límites de carga, entradas inválidas y denegación de permisos de dispositivo. Revisar atribución cartográfica y distintivos de simulación. Confirmar cuotas y disponibilidad del hosting y conservar datos sintéticos reproducibles para restauración.

Estado de fase 00: estas son medidas planificadas. No hay autenticación, RLS, almacenamiento, API ni controles operativos implementados o probados.
