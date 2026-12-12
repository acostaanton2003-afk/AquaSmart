# Fase 10: temas y modernización visual

## Decisión e implementación

El diseño anterior conservaba una buena organización por módulos, pero sus colores
literales dispersos dificultaban mantener una segunda paleta. Se conserva su estructura,
identidad, componentes y navegación. Bordes suaves, sombras discretas, espaciado y
etiquetas legibles modernizan la presentación sin reconstruir el dashboard.

`frontend/src/theme.css` centraliza superficies, textos, acentos, estados, módulos,
gráficos, agua y mapa mediante variables semánticas. Los alias existentes evitan duplicar
reglas. La paleta oscura parte de los colores solicitados; se aclaran textos azules y
críticos para mejorar contraste. Los estados siguen usando verde, ámbar y rojo, acompañados
de texto/iconos. El rojo no se utiliza como color de navegación.

`theme.ts` valida la preferencia `aquasmart-theme`, resuelve el sistema y aplica
`data-theme`/`color-scheme` antes de montar React. `useTheme.ts` mantiene la elección,
escucha cambios del sistema y aplica actualizaciones sin recargar componentes de negocio.
`ThemeToggle.tsx` presenta un botón nativo con nombre español y estado accesible.
No se guardan datos sensibles; el almacenamiento visual es independiente de SQLite.

El menú contraíble utiliza estado de presentación en App y CSS limitado a escritorio.
Los nombres accesibles permanecen aunque se oculten las etiquetas visuales. La navegación
móvil mantiene sus controles y cierre mediante Escape. Foco visible y botones nativos
permiten uso por teclado; las transiciones respetan `prefers-reduced-motion`.

Gráfico SVG, formularios, tablas, paneles y controles/popups de Leaflet consumen la misma
paleta. Las fotografías y mosaicos cartográficos mantienen sus colores originales: no se
aplican filtros que alteren evidencia ni se descargan mapas alternativos.

## Evidencia ejecutada

- 33 pruebas frontend aprobadas: 30 unitarias y tres integraciones reales contra FastAPI
  aislado. Incluyen preferencia del sistema, persistencia explícita, almacenamiento
  bloqueado/inválido y contracción del menú. TypeScript y compilación Vite correctos.
- Edge headless: ambos temas en 1440, 768, 390 y 360 px, zoom 100 %, sin desbordamiento
  horizontal de página ni excepciones JavaScript. Contracción/expansión de escritorio,
  apertura/cierre móvil, foco y activación por teclado comprobados.
- Tema explícito conservado tras recargar; sistema reactivo antes de elegir; elección
  explícita prevalece sobre cambios posteriores del sistema. Movimiento reducido verificado.
- Flujo real aislado: nivel bajo, posible desequilibrio, alerta, reporte con PNG sintético,
  fotografía cargada, estados Abierto → En progreso → Resuelto y restablecimiento que
  conserva el reporte. Cambiar temas conserva borrador y fotografía.
- Combinaciones revisadas de texto/superficie y acentos de módulos superan 4.5:1;
  bordes de campos y foco superan 3:1. Es una revisión acotada, no certificación WCAG.

El backend de prueba usó puertos 18090/15190, SQLite temporal y una copia de trabajo
aislada con allowlists adaptadas únicamente allí. No se tocaron sesión, reportes ni
base del usuario. No se repitió la suite backend: no cambió su código. La fase 09 conserva
la evidencia histórica de 252 pruebas backend. No se añadieron dependencias.

## Validación manual y límites

1. Ejecutar `Iniciar-AquaSmart.bat` y abrir la aplicación a zoom 100 %.
2. Antes de elegir tema, cambiar la preferencia del sistema y comprobar su aplicación.
3. Alternar sol/luna y recargar; comprobar que conserva la elección.
4. Contraer/expandir menú en escritorio; revisar nombres de botones y enlaces con Tab.
5. Revisar a 1440, 768, 390 y 360 px; abrir menú móvil, navegar y cerrar con Escape.
6. Revisar gráfico, filtros/popup del mapa, formularios, foto y seguimiento en ambos temas.
7. Iniciar un escenario y observar actualizaciones sin cambiar el tema ni el borrador.

Los mosaicos externos se desactivaron durante la automatización; su disponibilidad y
apariencia con cartografía real requieren revisión manual con internet. Se revisaron
capturas de paneles, formularios y mapa sin fondo; no cámara física ni lector de pantalla.
No se certifica compatibilidad con navegadores antiguos. localStorage es específico del
origen/perfil y puede bloquearse o borrarse; no sincroniza equipos. Para volver al modo
del sistema, eliminar únicamente la clave `aquasmart-theme` desde las herramientas del
navegador y recargar. No hay un tercer selector de sistema. La contracción del menú no
se persiste. Las limitaciones remotas, Docker y RA siguen siendo las ya documentadas.
