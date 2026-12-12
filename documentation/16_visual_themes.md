# Fase 10: temas y modernización visual

## Fase 10.1: experimento Glass/IoT

Base: main limpio y sincronizado, PR #8 (7296950); rama `feat/glass-dashboard-experiment`.
Se conserva la fase 10 integrada como referencia. Este experimento requiere aprobación
visual del usuario antes de commit/PR; no se cambia de versión ni se descartan archivos
automáticamente si el resultado no convence.

### Decisiones de presentación

- Paleta semántica menta/turquesa en oscuro y fondos claros con menta tenue en claro;
  textos/estados mantienen contraste. No se cambian los significados de advertencia y crítico.
- `glass.css` es una capa de presentación sobre los componentes existentes. Fondo con
  dos degradados ambientales estáticos, bordes suaves y reflejo interior discreto.
- Superficies de cristal con opacidad de aproximadamente 93 %. El fallback base es sólido.
  `@supports` activa blur de 6 px únicamente en las cuatro tarjetas de indicadores y el
  encabezado; los paneles grandes, formularios, mapa y tarjetas anidadas no usan blur.
  En móvil se desactiva el blur. No hay filtros sobre fotos ni mosaicos OSM.
- Detalles Bento en la composición interna de tanques: nivel y depósito alineados,
  entrada/salida en celdas separadas y capacidad legible. No se reordenan los módulos.
  La revisión de capturas detectó tarjetas demasiado estrechas a 768 px pese a no existir
  overflow de página. Se corrigió con columnas auto-fit de ancho mínimo adaptable de
  250 px, sin reducir el texto ni ocultar datos.
- La primera versión desplazaba únicamente un reflejo sobre un rectángulo. La validación
  manual mostró que no satisfacía la representación de olas; se sustituyó por SVG como
  se explica en la corrección siguiente. El punto de actividad conserva su comportamiento.
- Gráfico con relleno de mayor profundidad y sombra tenue; mismos puntos, escalas y valores.
  Barras de desplazamiento conservan tamaño normal, foco visible y controles nativos.
  Microinteracciones breves sin saltos de distribución; movimiento reducido desactiva
  animaciones/transiciones. Modo de colores forzados utiliza superficies del sistema.

### Verificaciones ejecutadas

- 30 pruebas unitarias frontend aprobadas; después, suite completa con **33 aprobadas**,
  incluidas tres integraciones HTTP reales aisladas. Se amplió la prueba existente de
  simulación para verificar el atributo de actividad al iniciar y pausar.
- TypeScript y Vite correctos. Sin paquetes nuevos ni cambios de backend/API/SQLite.
- Edge headless: ambos temas a 1440/768/390/360 px y zoom 100 %, sin desbordamiento
  horizontal ni excepciones JavaScript. Menú contraíble, móvil/Escape, teclado,
  persistencia de tema, gráficos, mapa sin mosaicos, formularios y fotografía comprobados.
- Flujo aislado: nivel bajo, posible desequilibrio, alerta, creación con PNG sintético,
  seguimiento hasta Resuelto y restablecimiento que conserva el reporte. Borrador y foto
  permanecen al cambiar tema. No se accedió a reportes del usuario.
- Actividad y reflejo activos al iniciar, detenidos al pausar y desactivados con
  `prefers-reduced-motion`. Se comprobó blur de 6 px en escritorio y ninguno en móvil.
- Pares semánticos revisados: textos >=4.5:1, bordes/foco >=3:1. Texto secundario sobre
  cristal compuesto con fondos del diseño: mínimo 5.52:1 claro y 6.86:1 oscuro. No es
  una certificación exhaustiva de accesibilidad. La alternativa sólida se comprobó con
  override de estilos en Edge; no se ejecutó un navegador antiguo sin soporte de blur.

### Rendimiento y límites

Una muestra real de 2.5 segundos con simulación activa en Edge headless produjo 136
intervalos rAF: mediana 16.7 ms y percentil 95 de 16.8 ms. Es observación puntual del
entorno local, con GPU deshabilitada; no mide coste GPU, batería ni rendimiento de un
teléfono físico y no compara rigurosamente con la fase 10. La revisión de capturas mostró
lectura estable; esa es una apreciación visual, no una medición de rendimiento.

El CSS compilado pasó de 51.18 a aproximadamente 55.3 kB (gzip 14.38 a 15.3 kB);
JavaScript se mantiene aproximadamente en 413.36 kB. Los efectos se limitan a evitar
capas grandes/nested blur, partículas o filtros sobre todo el dashboard. No hay servicios
ni solicitudes nuevas. Faltan revisión manual con GPU/dispositivo real, cámara física,
lector de pantalla y cartografía externa disponible. Los mosaicos se desactivaron en
automatización. Las pruebas usaron copia temporal, SQLite exclusivo y puertos 18090/15190.

### Validación visual requerida

Ejecutar `Iniciar-AquaSmart.bat` sin instalar nada adicional. Revisar a zoom 100 % los
cuatro anchos y ambos temas: tanques, tablas, historial, mapa, formularios y fotografía.
Iniciar/pausar simulación y comprobar que solo la actividad/reflejo se animan; activar
movimiento reducido y repetir. Probar teclado, foco y menú móvil/contraíble. Comparar con
fase 10 en GitHub antes de aprobar. Si la lectura o fluidez empeoran en el equipo de demo,
no integrar este experimento; preservar la versión anterior y acordar ajustes puntuales.

### Corrección: superficie de agua con olas SVG

Diagnóstico previo a editar: `TankCard` usaba un div con borde superior recto de 3 px.
En Edge, con simulación activa, el pseudo-elemento tenía `animation-name: water-light`,
duración 7 s y `animation-play-state: running`; su fondo cambió de 100 % a 96.58 % en
900 ms. El estado sí llegaba mediante `data-running` y el selector relacional CSS, sin
prop de simulación en el tanque. No existía geometría ondulada que mover; no era un
fallo del backend ni un override accidental. Movimiento reducido lo desactivaba correctamente.

`TankWater.tsx` dibuja dos capas de curvas Bézier periódicas y simétricas con degradado,
transparencia y desfase. Un clipPath independiente por instancia limita el dibujo al
interior. El grupo vertical tiene media `100 - porcentaje`; las capas internas se desplazan
con CSS transform en direcciones opuestas durante 2.5 y 4 s. La amplitud visible máxima
es 4.5 unidades del viewBox de 100 (aproximadamente 6 px en el tanque actual) y disminuye
cerca de los extremos. A 0 o sin muestra no hay paths; a 100 el área completa es plana y
llena, sin inventar aire ni agua exterior. Se conserva el valor original del medidor ARIA.

La media cambia con una transición de 1.2 s, desactivada con movimiento reducido.
Al pausar se conserva la fase ondulada alcanzada mediante animation-play-state; al
reanudar continúa. El estado de simulación sigue llegando por el selector CSS existente,
sin segundo reloj ni actualizaciones React por fotograma. La paleta de cada estado se
hereda de las variables semánticas. Se retiraron las reglas del rectángulo y del reflejo
para evitar estilos obsoletos. Distribución de tarjetas, backend y datos no cambian.

Validación de la corrección: Edge headless midió las matrices transform de ambas capas
en dos instantes separados aproximadamente 450 ms, para cada tema a 1440/768/390/360 px.
Activas, avanzaron aproximadamente +11 y -18 unidades SVG; al pausar, ambas diferencias
fueron cero; al reanudar volvieron a desplazarse. Con movimiento reducido ambas diferencias
fueron cero. Se comprobaron duraciones efectivas 2.5/4 s, curvas y capturas con superficie
ondulada, sin excepciones JavaScript ni overflow de página. La media visual fue 35 con
medición 65 %, sin alterar el medidor. También se verificó el escenario crítico real de
nivel bajo: medición 12 %, media visual 88 y degradado crítico heredado de la paleta.
Fixtures solo en el fetch del navegador comprobaron 0 % sin paths de agua y 100 % con
cobertura completa plana; no cambiaron datos del servidor.
Las pruebas unitarias añaden media 35/65 %, IDs únicos, muestras ausentes y límites.
Suite final: 35 pruebas frontend aprobadas, incluidas tres integraciones HTTP reales;
TypeScript y compilación Vite correctos. No se repitió backend, cuyo código no cambió.
Las comprobaciones se realizaron con SQLite/puertos temporales, sin usar reportes del usuario.

Para validar manualmente: iniciar con `Iniciar-AquaSmart.bat`, seleccionar Normal y observar
dos olas desplazándose en sentidos opuestos. Pausar: deben conservar una superficie
ondulada inmóvil; reanudar: deben continuar. Probar Nivel bajo para contrastar altura y
porcentaje y repetir en ambos temas. Con movimiento reducido activado deben quedar estáticas.
La geometría es una representación ilustrativa, no un modelo físico de oleaje ni volumen.
Compatibilidad comprobada en Edge moderno; sin soporte de :has la animación queda pausada.

Los apartados siguientes conservan la explicación y evidencia histórica de fase 10.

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
