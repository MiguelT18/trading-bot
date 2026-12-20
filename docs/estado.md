# Estado del proyecto

Foto del momento actual. Se **reescribe** para reflejar la realidad, no es un historial
(para eso está el [CHANGELOG](../CHANGELOG.md)).

## Ahora
- **Objetivo (DEC-057):** rentabilidad con seguimiento de tendencia en varios mercados reales, mostrados en Zentora.
  Los índices sintéticos se [archivaron](archivo/sinteticos/README.md). **No hay ventaja demostrada.**
- **Etapa 10 (DEC-058), aprueba en el descubrimiento:** cobrar la financiación en BTC y ETH rinde un 7,26 % anual en
  2020-2024 tras costes, con mucho menos en 2022 y 2023. Falta que Miguel autorice la confirmación (2025-2026), sin
  mirar. Cifras y riesgos en [Financiación](14-financiacion.md). `python -m nexa financiacion`.
  El comando de la confirmación (`financiacion-confirmacion`) está listo y en revisión; no se ha abierto.
- **Fase actual:** etapa 7, gráfico de Zentora y guía al trader. Sprints y tareas en el [Tablero](tablero.md); los
  agentes siguen el [Proceso de trabajo](10-proceso-de-trabajo.md).
- **Mercados en Zentora:** 12 (BTCUSD, ETHUSD, oro, plata, 4 pares de divisas y 4 índices bursátiles), con velas en
  vivo de la API pública de Deriv, de 1m a 1D (`python -m nexa servir` y `npm run dev` en `zentora/`). El petróleo no
  está: esa API no lo da. Contrato, lote, spread y swap de cada uno en `config.yaml` (`mercados`), leídos de la web
  de Deriv el 2026-12-20; el spread es el mínimo publicado.
- **Carpetas (DEC-048):** `nexa/` (el agente, en Python), `zentora/` (la app, Next.js) y `tests/`; los
  comandos son `python -m nexa ...` desde la raíz.
- **E7.2-a:** la app rechaza peticiones con otro nombre de equipo (`zentora/src/proxy.ts`), hay pruebas de
  que la API solo escucha aquí y respeta el ritmo de Deriv, y la guía explica cómo arrancarla. Revisado.
- **Ficha de riesgo (E7.3-a, DEC-057):** pérdida, ganancia, spread, swap (se paga o se cobra), lote máximo y avisos
  en los 12 mercados. Los importes en yenes y euros se pasan a USD con el último cierre diario.
- **E7.3-b:** la ficha ya no avisa de más en el límite exacto de 2 USD y rechaza números descomunales (400).
  Revisado y publicado en la 0.39.1. Queda un caso extremo en E7.3-c.
- **Dibujos automáticos (E7.3):** el gráfico muestra las zonas de liquidez más cercanas (3 por lado), las últimas
  barridas (10 por lado) y la tendencia de 1H y 15m, sin la vela en formación (`nexa/analisis/dibujos.py`, ruta
  `/api/dibujos`). Se pueden ocultar. Aprobado en la segunda revisión y publicado en la 0.40.0; detalles menores en E7.3-e.
- **Descarga:** `python -m nexa descargar` baja las velas de los mercados de `config.yaml`, sin token, y se detiene
  si fallan dos archivos seguidos.
- **Laboratorio que se conserva:** backtest (hay que definir `backtest.tramos`; solo mercados en USD), referencia al
  azar, filtros de descarte, temporalidades, BTC y tendencia multiactivo. La tendencia por fuerza (DEC-024) y las
  zonas se ajustaron con un índice sintético: en mercados reales son un **supuesto**.
- **Datos locales:** los de Boom y Crash y las marcas de la revisión a ciegas están en `datos/archivo/sinteticos/`.
- **Versionado (DEC-031):** `scripts/versiones.py` valida los commits (hook `commit-msg`, Conventional
  Commits) y calcula, comprueba y etiqueta la versión SemVer; versión actual (0.42.0) en `nexa/__init__.py`. La etiqueta
  `v0.39.1` quedó en el commit anterior al de publicación (mismo código, sin el número nuevo) y no se mueve.
- **Nada sin subir (DEC-032):** el hook Stop de `scripts/contexto.py` avisa si quedan cambios sin
  confirmar o commits sin subir antes de terminar.
- **Acceso a Zentora (DEC-034):** el proyecto `zentora` de Supabase existe (organización Personal
  Projects, plan gratuito, región São Paulo), con el registro público desactivado y
  `supabase/migrations/0001_acceso.sql` aplicado (tabla `solicitudes` con RLS: el público solo
  inserta). Falta que Miguel ponga `SUPABASE_URL` y `SUPABASE_SERVICE_ROLE_KEY` en su `.env`. `python scripts/alta_usuario.py <correo> "<nombre>"`
  crea la cuenta de una persona aceptada con usuario y contraseña al azar (lee `SUPABASE_URL` y
  `SUPABASE_SERVICE_ROLE_KEY` del `.env`).
- **Riesgo:** la pérdida máxima por operación es 2 USD (DEC-037), ver [Riesgo](03-gestion-de-riesgo.md).
- **BTC en Binance (etapa 8), cerrada (DEC-054):** se midieron reglas de liquidez, las entradas de Miguel, datos que no
  son precio, calendario macro y LightGBM. Solo la señal del público (ratio de cuentas muy corto, 4H) pasó en
  entrenamiento y validación; en la reserva, abierta una vez, **no se confirmó** (126 operaciones, +0,023R netas,
  supera al 81 % del azar y hacía falta el 95 %). Cifras en [BTC en Binance](12-btc-binance.md). El código y los
  comandos `btc*` y `descargar-binance` quedan como registro. Nunca se operó.
- **Miedo y codicia (E8.15, DEC-055):** `python -m nexa btc-miedo`. Comprar con miedo extremo y vender con codicia
  extrema pierde tras costes (132 operaciones, −0,10R): **no aprueba**; el sentimiento solo sirve como contexto en
  Zentora. La confirmación no se miró. Revisado y
  publicado en la 0.39.0.
- **Etapa 9 cerrada sin ventaja (DEC-056):** la tendencia de 12 meses en 13 mercados, sin optimizar, no aprueba
  (Sharpe 0,17 tras costes y peor caída del 60 %). La reserva no se ha mirado. Cifras en
  [Tendencia en varios mercados](13-tendencia-multiactivo.md#resultado-en-el-descubrimiento-e91-2026-12-20).
- **Siguiente paso:** Miguel decide cómo seguir buscando ventaja, ya que la etapa 9 no aprobó. En Zentora quedan las
  líneas y textos que pida el chat (E7.3-d) y el chat (E7.4).
- **Tamaño y capital (DEC-060, E4.8):** un % fijo del saldo actual (0,5 a 1, por defecto 0,5). La ficha tiene la opción
  «Riesgo % del saldo», apagada si no se escribe; lo demás no cambia. Está en la app. Revisado y publicado en la 0.42.0. Por decidir: si el
  máximo de 2 USD por operación sigue valiendo cuando la cuenta crezca.
  Los aportes de dinero y la regla de parada están escritos, sin programar (E4.9).
- **Límites en % del saldo (DEC-061):** 1 % por operación, 2 % al día y 3 % abierto. Escritos, **sin programar**
  (E4.10): la ficha y el backtest usan todavía 2 y 5 USD.

## Etapas

| Etapa | Descripción | Estado |
|---|---|---|
| 0 | Diseño, estructura y documentación | Hecha |
| 1-3 | Sintéticos: estrategia de spikes, filtro de IA y refuerzo ([archivo](archivo/sinteticos/README.md)) | Cerradas sin ventaja (DEC-041) |
| 4 | Personalización, modos automático y manual, MT5 y prueba en demo | En pausa |
| 5 | Estilo largo plazo (holdear varios días) | Sustituida por la 9 (DEC-057) |
| 6 | Dinero real con importes pequeños (solo si Miguel lo decide) | En pausa |
| 7 | Zentora: gráfico de velas propio con chat de IA | En curso |
| 8 | Buscar ventaja en BTC (Binance) | Cerrada sin ventaja (DEC-054) |
| 9 | Seguimiento de tendencia en varios mercados | Cerrada sin ventaja (DEC-056) |
| 10 | Cobrar la financiación de futuros de cripto | Aprueba en descubrimiento; confirmación sin mirar |

Detalle de cada etapa y su criterio de paso en el [Plan de trabajo](08-plan-de-trabajo.md).

## Preguntas pendientes para Miguel
- ¿El máximo de 2 USD por operación sigue valiendo cuando la cuenta crezca (DEC-059)? Y falta la cifra del riesgo
  abierto total. No urgen mientras no se opere. Antes del chat (E7.4) habrá que elegir el modelo de lenguaje y aceptar su coste.

## Por comprobar
- **Control de cuenta demo:** la regla antigua (token que empieza por `VRTC`) no aparece en la
  documentación actual de Deriv. La API nueva separa los WebSocket `demo` y `real`. Diseñar la
  comprobación sobre eso **antes** del modo automático.
- **Token de Deriv expuesto:** Miguel pegó uno en el chat el 2026-11-30 y después dijo que ya
  guardó el suyo en `.env`. Falta confirmar que revocó el expuesto y que es otro.
- **Contraseña de MT5 expuesta:** Miguel pegó la de su cuenta demo en el chat el 2026-11-30.
  Debe cambiarla.
- **OneDrive:** la carpeta del proyecto se sincroniza con la nube, también un futuro `.env`.
  Decidir cómo evitarlo antes del modo automático (afecta a DEC-007).
