# 17. Rediseño de Zentora (E7.14)

> **Aprobado por Miguel el 2026-12-22 (DEC-070).** Pantalla principal aprobada; el chat, hecho y pendiente de su visto
> bueno. El mosaico y el tema claro son de DEC-073. Faltan la ficha, los ajustes y los estados restantes. No toca la lógica de Nexa, la API ni la
> [capa del gráfico](11-diseno-zentora.md#gráfico-dec-069) (E7.15).

## Objetivo
Interfaz minimalista y profesional, oscura, con un solo color de acento, superficies por tonos y el gráfico como
protagonista. Se inspira en Spotify sin copiar su marca, su logotipo ni su verde. Se usa en móvil, tableta y escritorio.

Las capturas y maquetas se generan en `datos/rediseno/` (fuera de Git): `antes/` y `propuesta/`.

## Problemas de la interfaz actual
Medidos en 390×844, 768×1024, 1440×900 y 844×390 (2026-12-22).

1. **El gráfico no manda en móvil:** ocupa 391 de 844 px; la cabecera y la franja de análisis gastan unos 190.
2. **Al arrastrar el stop en móvil no se ve cuánto se pierde:** el resultado queda debajo de seis campos, en un panel
   que hay que desplazar.
3. **Controles con aspecto del navegador:** selects, casillas, botones, campos numéricos y desplegable.
4. **Zonas táctiles pequeñas:** casillas de 13×13, selects y botones de 24 a 27 px de alto, pestañas de 39.
5. **Cifras incoherentes:** «48856,45» en los campos, «48856.45» en el eje y «4.24 USD» en la ficha; sin separador de
   miles.
6. **Ruido:** «Barrida» repetido en cada flecha, avisos largos siempre a la vista y títulos duplicados con las pestañas.
7. **Etiquetas de precio amontonadas:** el último precio tapa la de la entrada; en móvil las zonas ocupan mucho ancho.
8. **Sin estilos de foco, puntero encima ni carga;** el único vacío es el de la operación.
9. **Pestañas sin flechas del teclado.** Se anuncian como pestañas, pero no se comportan como tales.
10. **«Quitar» borra la operación sin deshacer.**
11. **Ficha alargada:** en tableta los campos miden 736 px de ancho.

### Revisión con las Web Interface Guidelines
- `componentes/Grafico.tsx` (selects): sin color de fondo ni de texto propios; con Windows en oscuro depende del
  navegador.
- `componentes/Grafico.tsx` (pestañas): sin manejo de flechas.
- `componentes/FichaRiesgo.tsx`: campos sin `name` ni `autocomplete`; importes con `toFixed` en vez de `Intl`; «Quitar»
  sin deshacer.
- `app/layout.tsx`: sin `theme-color` ni zonas seguras (`env(safe-area-inset-*)`).
- `app/globals.css`: sin `:focus-visible`, `:hover`, `touch-action` en los controles ni `overscroll-behavior`.

## Elementos nativos del navegador
| Elemento | Dónde | Plan |
|---|---|---|
| `select` | Mercado y temporalidad (`Grafico.tsx`), modelo (`Ajustes.tsx`) | Componente propio; temporalidad como botones segmentados |
| `checkbox` | Zonas y Barridas (`Analisis.tsx`) | Interruptor propio |
| `radio`, `range`, fecha | No hay | El deslizador, solo si hace falta para el ancho del panel |
| `number` | Seis campos de la ficha (`FichaRiesgo.tsx`), con flechas del navegador | Campo numérico propio, con coma decimal y teclado numérico |
| `textarea` | Pregunta del chat (`Chat.tsx`), con tirador para agrandar | Nativo estilizado, que crece solo |
| `button` | Todos los paneles | Nativo estilizado |
| `details` / `summary` | Opciones avanzadas (`Ajustes.tsx`) | Componente propio desplegable |
| Atributo `title`, `alert`, `confirm` | No hay (los «Entrada», «Stop» y «Zona» del gráfico son de la librería) | Ayudas y diálogos propios cuando hagan falta |
| Barras de desplazamiento | Panel lateral, `textarea` y lista de los selects | Estilizadas |
| Foco | El del navegador en todo | Anillo propio de 2 px del color de acento |
| Autocompletado | Sin declarar en los campos numéricos y el chat | `autocomplete="off"` y `name` en cada uno |
| Arrastre y cursor | Líneas de la operación, `ns-resize` (`capa/lineas.ts`) | Se mantiene; los campos son la alternativa de teclado |

## Diseño aprobado
La disposición de la dirección A («Paneles») desde 1024 px de ancho y la de la B («Lienzo») por debajo. Es **una sola
app**: mismos componentes, iconos, tipografía, radios y colores; solo cambia la colocación.

### Condiciones
1. Un único acento, el azul lavanda. Tema oscuro por defecto y claro a elección (DEC-073), con los colores en variables.
2. B por debajo de 1024 px y A desde 1024 px; un móvil en horizontal usa siempre B (con menos de 500 px de alto).
3. No hay pantallas duplicadas: un gráfico y los mismos paneles. Al girar o cambiar el tamaño no se pierden el mercado,
   el zoom, los dibujos, la operación ni el chat.
4. En A, el panel lateral se pliega y se ajusta de ancho. En B, los paneles van en un panel inferior deslizable.
5. En B, los controles nunca tapan la última vela, la escala de precios ni las líneas de entrada, stop y objetivo, y se
   ocultan mientras se arrastra el gráfico.
6. Al arrastrar el stop o el objetivo, la pérdida o ganancia se ve junto al cursor o al dedo.
7. Las barridas son solo flechas; al tocar, pasar el ratón o enfocar una se ve qué es y su precio. Hay una leyenda.
8. Un solo formato de precio, según los decimales de cada mercado.
9. Estados diseñados: barridas, carga, vacío, error, sin conexión y cupo del chat agotado.
10. Las tipografías van incluidas en la app: no se piden a Google.

### Barra abajo (DEC-078)
La barra de controles va **debajo del gráfico**, donde alcanza el pulgar, y sus menús se abren hacia arriba.
- **Escritorio:** mercado, temporalidad en un desplegable con estrella y las favoritas al lado, de menor a mayor (se
  recuerdan en el navegador; de partida 5m, 15m, 1H y 4H).
- **Por debajo de 1024 px:** cuatro controles en una fila (solo mercado y temporalidad con caja), sin favoritas; la
  temporalidad se elige en una hoja con botones grandes y la cuenta pasa a «Ajustes».

### Mosaico (DEC-073)
Desde 1024 px, cuatro piezas separadas: arriba, a todo lo ancho, la barra del usuario («En vivo», tema y menú de la
cuenta: mi perfil, ajustes, tema y cerrar sesión); debajo, a la izquierda, los controles del gráfico (mercado,
temporalidad y «Dibujar», solo con icono hasta 1280 px) y el gráfico; a la derecha, el panel de siempre.
«Mi perfil» abre una ventana (hoja inferior por debajo de 1024 px) y «Ajustes», su pestaña del panel; el panel no tiene pestaña de perfil. Por debajo de 1024 px no hay barra aparte: el icono de la cuenta va
con los controles, para no quitar alto al gráfico.

El tema se guarda en el navegador y se aplica antes de pintar. El gráfico cambia de colores sin perder el zoom.

### Ventana de mercados (petición de Miguel, 2026-12-23)
El mercado no se elige en un desplegable: se abre una ventana (hoja inferior por debajo de 1024 px) con un buscador por
nombre o tipo y los mercados agrupados. Cada fila lleva a la izquierda el nombre y qué es, y a la derecha el precio y el
cambio desde el cierre del día anterior, en verde o rojo y siempre con flecha y signo. Los precios se piden con la
app al cargarse y mientras la ventana está abierta; los últimos se recuerdan 10 minutos en el navegador, para que la
lista salga llena.

### Panel inferior (ajustes de Miguel, 2026-12-23)
- Cerrado muestra las tres pestañas (solo iconos en móviles estrechos) y, con una operación colocada, lo que se
  pierde y se gana. En tableta, además, «Preparar operación»; en el móvil ese botón está dentro de «Operación».
- Tocar cualquier pestaña lo abre; la de Nexa, del todo.
- Se arrastra entre el alto cerrado y el de pantalla completa, sin pasar de ninguno.

### Ayudas
Un botón «i» junto a lo que necesita explicación (en la ficha: ganancia por cada 1 arriesgado, spread y swap). Se abre
al pasar el ratón, al enfocar con el teclado y al tocar; se cierra con Escape o fuera. Dice qué es y cómo afecta a la
operación, con sus cifras. Con ratón, la zona sensible del botón es de 24 px; en pantallas táctiles, de 44 px.

### Capas del gráfico
No tienen botón en la barra (petición de Miguel, 2026-12-24): van en «Ajustes», en «En el gráfico», con una tarjeta
por capa (icono, muestra de su trazo y nombre) y «Ocultar todas» o «Mostrar todas»; las zonas llevan a la vista «No son
entradas» y la explicación larga está en la ayuda de cada una. La tendencia se lee sobre el gráfico desde 1024 px; por
debajo ya no se muestra.

### Quitar una operación
Un diálogo propio dice qué operación se quita, con «Cancelar» (con el foco) y «Quitar», y la casilla «No volver a
preguntar». La pregunta está activada por defecto y se cambia en «Ajustes». Sin ella, un aviso ofrece «Deshacer»
durante 6 segundos (no se va mientras se señala o se enfoca).

### Dibujar
El botón «Dibujar» (solo el icono por debajo de 1024 px) ofrece línea horizontal, línea de tendencia y zona, y lista los
dibujos del mercado. Se ponen tocando el gráfico (arrastrando se sigue desplazando) o con «Ponerlo en el último precio».
Se mueven enteros o por un extremo (con el dedo, tras tocarlos para elegirlos, y así el resto sigue desplazando el
gráfico); caben 20 por mercado y lleno no se borra ninguno solo; el elegido muestra sus precios para escribirlos, borrar y deshacer (también Supr,
Ctrl+Z y Escape). Se guardan en este navegador, por mercado **(provisional: falta que Miguel lo confirme)**; el deshacer
dura hasta recargar o cambiar de mercado.

### Lo que dibuja Nexa
El paso que se lee se pinta entero; los anteriores quedan tenues y sin rótulos. Si lo que explica está fuera de la vista,
el gráfico se desplaza hasta ello y vuelve después, igual al avanzar que al retroceder. Los precios del texto se pulsan
para señalarlos. Los dibujos siguen al cambiar de temporalidad, con el aviso de en cuál se calcularon. «Copiar a mis dibujos» convierte en tuyos las líneas, zonas y tendencias del paso.

En la cabecera del chat, «Limpiar dibujos» quita los de Nexa y los del trader en ese mercado, y el mismo botón los
devuelve. Las zonas y barridas automáticas no: se ocultan en «Ajustes».

### Lo que se recuerda
En el navegador quedan el mercado, la pregunta antes de quitar, la temporalidad, la pestaña elegida, las capas, el panel plegado y su ancho, el modelo
del chat. La operación y la conversación no se guardan.

### Chat (hecho el 2026-12-23)
- El botón de enviar solo aparece cuando hay texto, con una transición; el micrófono va dentro del campo.
- Conversación con tus mensajes a la derecha y los de Nexa a la izquierda, y el campo fijo abajo, que crece con el texto.
  Con ratón, Intro envía y Mayús+Intro salta de línea; en pantallas táctiles se envía con el botón.
- Estados: bienvenida con preguntas sugeridas (tocar una la envía), escribiendo, error, sin conexión y cupo agotado (la pregunta vuelve al
  campo).
- En una respuesta anterior, «Ver el paso N en el gráfico» la reabre en ese paso, con sus dibujos y sus mandos; la
  que se veía queda como texto. La conversación se pierde al recargar o al cambiar de mercado.
- La respuesta que se ve (la última, al llegar) se recorre paso a paso: anterior, siguiente, repetir desde el primero, borrar dibujos y progreso
  («2 de 5»). Cada vez que se enseña
  un paso, al avanzar, al retroceder o con «Ver en el gráfico», su texto entra con una transición corta y sus dibujos se
  vuelven a trazar; los de pasos anteriores se quedan quietos. Sin movimiento si el sistema lo pide.
- Borrar los dibujos deja «Deshacer» en el mismo botón (también Ctrl+Z, salvo al escribir): vuelven al mismo paso.
- Por debajo de 1024 px, «Ver en el gráfico» baja la hoja para ver lo que Nexa ha dibujado.
- **Dictado (DEC-071):** reconocimiento de voz del navegador. Antes del primer uso se avisa de que el audio sale del
  equipo (en Chrome va a Google); el texto se revisa antes de enviarlo y el micrófono se cierra si el chat deja de
  verse. Donde el navegador no lo tiene, no sale el botón y se dice.

### Sistema
| Nombre | Color |
|---|---|
| Fondo, superficie 1, 2 y 3 | `#0b0c10`, `#15171d`, `#1f222b`, `#2b2f3a` |
| Texto y texto suave | `#eceef4`, `#a2a7b8` |
| Acento (azul lavanda) | `#9db1ff` |
| Sube, baja y zona | `#3fbf9f`, `#ff7a72`, `#c9a86a` |

En el oscuro, todo el texto cumple AA (mínimo medido 5,6:1). El claro usa fondo `#e9ebf1`, superficie `#ffffff`, texto
`#15171f` y el acento oscurecido `#3d52bd`; sus contrastes no se han medido uno a uno.

- **Tipografía:** Figtree, incluida en la app, con cifras tabulares. Tamaños 12, 14, 16, 20 y 26 px.
- **Espacios:** múltiplos de 4. **Radios:** 10 px en paneles y 8 px en controles.
- **Zonas táctiles:** 44 px como mínimo.
- **Movimiento:** 120, 200 y 280 ms, solo con `transform` y `opacity`; con `prefers-reduced-motion`, sin desplazamientos.
- **Ganancia y pérdida:** signo, icono y palabras además del color; velas alcistas huecas y bajistas rellenas.
- **Iconos:** [Lucide](https://lucide.dev) (ISC).

### Logotipo (DEC-080)
Una Z de dos piezas que encajan (el trader y Nexa), con «Zentora» en Figtree. **Es el único logotipo de la app:** no se
dibuja otro ni se escribe «Zentora» como texto donde va la marca. Los archivos están en `zentora/public/marca/`.

| Dónde | Qué usar |
|---|---|
| Dentro de la app (cabecera, acceso, presentación) | `src/componentes/Logo.tsx`: `<Logo alto={28} />`, o `soloSimbolo` si no cabe la palabra. Toma `--texto` y `--acento`, así que sigue el tema elegido |
| Pestaña del navegador | `favicon.svg` (sigue el tema del sistema) |
| Icono de la app | `icono-180.png` (Apple), `icono-192.png` e `icono-512.png` (cuadrados, el sistema los redondea); `icono-app.svg`, ya redondeado |
| Fuera de la app (correos, documentos) | `logotipo-claro.svg` sobre fondo claro, `logotipo-oscuro.svg` sobre fondo oscuro; los `simbolo-*`, sin la palabra |
| Un solo color | `una-tinta.svg` |

- «Claro» y «oscuro» son el fondo donde se pone. Dentro de la app no se eligen a mano: lo hace `Logo.tsx`.
- Por debajo de 25 px, `Logo.tsx` usa un dibujo con el corte más ancho; el favicon ya lo lleva.
- No se deforma, no se gira ni se cambian sus colores. Si cambia `--acento`, hay que rehacer los archivos de `marca/`.
- El título de la página sigue siendo un `<h1>`: `<h1><Logo /></h1>`; el dibujo ya dice «Zentora» al lector de pantalla.

En móvil, la pantalla principal no enseña la marca: su título está oculto para que los controles quepan en una fila.
La presentación (`/`) es oscura en los dos temas y por eso le da al logotipo su azul claro.

### Presentación (DEC-083)
Ruta `/`, siempre oscura. Cuatro partes: portada, «Zentora y Nexa», «Lo que no hace» y la lista de espera. Sin cifras.

- **Portada:** titular arriba, vídeo en el centro y debajo la frase y el botón. Cabe entera en la primera pantalla.
- **Desbloqueo:** la primera vez no se desplaza hasta que el vídeo termina o se salta («Saltar», al pasar de la mitad).
  Se suelta solo si falla, no puede arrancar o no avanza en 8 s. No bloquea con menos movimiento, al entrar con ancla ni
  si ya se vio en la sesión (solo cuenta verlo o saltarlo). El botón «Unirme a la lista de espera» también desbloquea.
- **Reproductor propio:** pausa, saltar, sonido (empieza mudo), subtítulos y pantalla completa.
- **Neón:** dos luces (lavanda y verde) recorren el borde del vídeo (16 s) y, más suaves, los de las tarjetas (14 s).
  Con el cursor o el teclado en el vídeo se paran y se enciende todo el contorno. Sin filtros en movimiento, por coste.
- **Fondo:** red de puntos unidos, en un lienzo, a 30 fotogramas por segundo; quieta con menos movimiento.
- **Lista de espera:** nombre y correo; un repetido ve el mismo aviso que uno nuevo.

## Base de componentes
**[React Aria Components](https://react-spectrum.adobe.com/react-aria/)** (Adobe, Apache 2.0, versión 1.23.0,
compatible con React 19). Frente a Radix (MIT), trae además selector con búsqueda y campo numérico que entiende la
coma decimal, que Zentora necesita. El panel inferior deslizable no lo da ninguna de las dos: se construye encima.
