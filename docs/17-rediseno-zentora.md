# 17. Rediseño de Zentora (E7.14)

> **Propuesta, pendiente de que Miguel la apruebe.** No se ha cambiado la app. No toca la lógica de Nexa, la API ni la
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
| Arrastre y cursor | Líneas de la operación, `ns-resize` (`lineas.ts`) | Se mantiene; los campos son la alternativa de teclado |

## Sistema común a las dos direcciones
- **Tema:** solo oscuro **(por aprobar)**. Hoy sigue al sistema y tiene también claro.
- **Tipografía:** una sola familia, servida desde la propia app, con cifras tabulares. Tamaños 12, 14, 16, 20 y 26 px;
  pesos 500, 600 y 700.
- **Espacios:** múltiplos de 4: 4, 8, 12, 16, 24 y 32.
- **Zonas táctiles:** 44 px como mínimo.
- **Movimiento:** 120 ms (puntero y pulsación), 200 ms (menús y pestañas) y 280 ms (paneles), solo con `transform` y
  `opacity`. Con `prefers-reduced-motion`, sin desplazamientos.
- **Ganancia y pérdida:** signo, ▲▼ y palabras además del color; velas alcistas huecas y bajistas rellenas; stop,
  entrada y objetivo con trazos distintos.
- **Cifras:** formato español en toda la app, también en el eje del gráfico.

## Dirección A: «Paneles»
Superficies redondeadas separadas 8 px: barra arriba, gráfico en su panel y panel lateral ajustable. Figtree; radios de
10 px (paneles) y 8 px (controles). En móvil, gráfico y debajo un panel con las pestañas y las dos cifras.

| Nombre | Color |
|---|---|
| Fondo, superficie 1, 2 y 3 | `#0b0c10`, `#15171d`, `#1f222b`, `#2b2f3a` |
| Texto y texto suave | `#eceef4`, `#a2a7b8` |
| Acento (azul lavanda) | `#9db1ff` |
| Sube, baja y zona | `#3fbf9f`, `#ff7a72`, `#c9a86a` |

## Dirección B: «Lienzo»
El gráfico llega a los bordes; mercado, temporalidad y capas flotan sobre él. A la derecha, el panel y una columna con
Operación, Nexa y Ajustes. Albert Sans; radios de 18 px y controles en forma de píldora. En móvil, gráfico a pantalla
completa, una tarjeta flotante con las dos cifras y barra inferior.

| Nombre | Color |
|---|---|
| Fondo, superficie 1, 2 y 3 | `#101113`, `#18191c`, `#232428`, `#313237` |
| Texto y texto suave | `#f1f0ee`, `#aaa9a6` |
| Acento (lila orquídea) | `#e0a8f0` |
| Sube, baja y zona | `#46c3b0`, `#f57a6c`, `#8f8e8a` |

El acento orquídea se confunde con el violeta de las barridas y el magenta de los dibujos del chat: con B, las barridas
pasan a gris y los dibujos de Nexa usan el acento.

**Contraste:** en las dos, todo el texto cumple AA (mínimo medido 5,4:1). Los bordes entre superficies (1,3:1 a 1,4:1)
son solo decorativos: los controles se distinguirán por relleno, texto y foco.

**Recomendación:** B, porque cumple mejor «el gráfico es el protagonista». Su coste: los controles flotantes pueden
tapar velas y hay que reservarles margen.

Las maquetas son estáticas, con velas reales de BTCUSD 15m. No dibujan las barridas ni todos los estados.

## Base de componentes (para la fase 2)
**[React Aria Components](https://react-spectrum.adobe.com/react-aria/)** (Adobe, Apache 2.0, versión 1.23.0 de
2026-12-02, compatible con React 19). Frente a Radix (MIT), trae además selector con búsqueda y campo numérico que
entiende la coma decimal, que Zentora necesita. El panel inferior deslizable no lo da ninguna de las dos: se construye
encima. Los avisos flotantes pueden seguir marcados como inestables **(supuesto)**; se comprueba antes de usarlos.

## Preguntas para Miguel
1. ¿Dirección A o B?
2. ¿Solo oscuro, o se conserva también el claro?
3. ¿Se quita el texto «Barrida» de las flechas y queda solo la flecha, con su explicación en «Capas»? Es un cambio de
   presentación en `dibujos.ts`.
