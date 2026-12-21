# 11. Diseño de Zentora (E7.1)

> Aprobado para empezar por Miguel el 2026-12-19, en el navegador (DEC-044). Lo marcado **(supuesto)** no está confirmado.

## Qué es
**Zentora** es la app: un gráfico de velas de mercados reales con un chat al lado, donde responde
**Nexa**, el agente de IA (DEC-047). **Guía, no predice**
(DEC-042): explica lo que se ve y, antes de una operación que propone el usuario, muestra cuánto
arriesga y cuánto cuesta. **No abre, cambia ni cierra operaciones** (DEC-043).

## Qué no hace
- Todavía no propone entradas ni puntúa probabilidades: no hay ventaja demostrada. Llegará en la
  [etapa 12](08-plan-de-trabajo.md#etapa-12--de-la-guía-al-automático), si lo demuestra (DEC-064).
- No usa la contraseña de MT5 ni el token de Deriv: las velas en vivo salen de la API pública.

## Pantallas
| Pantalla | Contenido |
|---|---|
| Iniciar sesión | Usuario y contraseña (DEC-034, E7.8) |
| Gráfico | Mercado (12: sin petróleo, que la API pública no da), temporalidad (1m, 5m, 15m, 30m, 1H, 4H, 1D), velas en vivo, zoom y desplazamiento. A la derecha, el chat |
| Mi operación | Sobre el gráfico: líneas de entrada, stop y objetivo que el usuario arrastra, y la ficha de riesgo |
| Novedades | Notas de cada versión (E7.7) |

## Cesta de mercados (DEC-065)
| Grupo | Fuente | Estado |
|---|---|---|
| Divisas, metales, índices bursátiles, BTC y ETH (12) | API pública de Deriv | En la app |
| Sintéticos: Boom, Crash, Step 100 y otros | API pública de Deriv | E7.11 |
| Más cripto | Binance | E7.12 |
| Mercados de Interactive Brokers | IBKR, con IB Gateway abierto | E7.13 |

En los sintéticos la guía es solo técnica: su precio lo genera Deriv, así que no hay noticias que lo muevan. La app debe
avisar de que en Boom y Crash no apareció ventaja tras costes (DEC-041).

## Ficha de riesgo
Al colocar entrada, stop, objetivo y lote muestra, calculado por el programa (nunca por el chat):
- pérdida en USD si salta el stop, con spread; con el saldo que escriba el usuario, si pasa de los límites de
  DEC-061 (1 % por operación, 2 % al día), el recordatorio del riesgo abierto y el lote para arriesgar un 0,5 %
  (o el porcentaje que escriba, hasta el 1 %);
- coste del spread y swap por cada noche abierta;
- lote mínimo del mercado y el lote máximo que respeta el límite;
- ganancia si llega al objetivo y relación con la pérdida;
- aviso: un hueco o un movimiento brusco puede saltarse el stop y perder más de lo calculado.

Los datos de cada mercado están en `config.yaml` (`mercados`). En los que cotizan en yenes o euros, los importes se
pasan a USD con el último cierre diario.

## Nexa, la guía en el chat
- **Explica** lo visible: tendencia medida en 1H y 15m, zonas de liquidez y barridas,
  y lo dibuja mientras lo cuenta (E7.3 y E7.4).
- **Responde** preguntas sobre el gráfico y sobre la ficha (E7.5).
- **Reglas:** nunca dice que comprar o vender tenga ventaja; los números salen del programa, no del
  modelo de lenguaje; si no tiene el dato, lo dice.

### Dibujos automáticos (E7.3)
`nexa/analisis/dibujos.py` los calcula y `/api/dibujos` los entrega como datos; la app los pinta y se pueden ocultar.
- **Zonas:** las 3 de liquidez más cercanas bajo los mínimos y sobre los máximos, en la temporalidad del gráfico.
- **Barridas:** las 10 últimas de cada lado, como flechas.
- **Tendencia:** la fuerza de 1H y 15m (DEC-024).
- Solo cuentan las velas cerradas: la última de Deriv, en formación, se descarta siempre. Los parámetros se ajustaron con un índice sintético: en mercados reales son un
  **supuesto**, y la pantalla lo avisa.

## Cómo está hecho
```
Deriv (API pública) ─> Nexa (Python, :8765, solo API) <─ /api ─ Zentora (Next.js, :3000) <─ Navegador
                        velas, medidas, zonas, riesgo              gráfico y chat
                        └─> Modelo de lenguaje (texto y qué dibujar)
```
- Son dos servicios (DEC-045): la interfaz en Next.js con Lightweight Charts y la API en Python. Los dos
  escuchan solo en `127.0.0.1`; el navegador habla con Next.js, que reenvía `/api` a Python, así que no
  hace falta abrir CORS.
- La parte en Python reutiliza `nexa/mercado`, `nexa/mercado/velas.py` y `nexa/analisis`.
- Los dibujos viajan como datos (tipo, temporalidad, horas y precios), el formato de E4.2.
- La clave del modelo de lenguaje vive en `.env` del lado de Python, nunca en la interfaz.

## Modelo de lenguaje (DEC-066)
- **Proveedor:** OpenRouter, una sola clave para todos los modelos (`OPENROUTER_API_KEY` en `.env` **(supuesto)**; la crea
  y la pone Miguel).
- **Automático por defecto:** DeepSeek V4 y, si falla, Qwen. OpenRouter lo hace solo con la
  [lista `models`](https://openrouter.ai/docs/guides/routing/model-fallbacks) de la petición.
- **Elegir modelo:** solo en los ajustes, como opción avanzada (E7.4-b).
- **Configurable:** principal y reservas en `config.yaml`. Los nombres exactos caducan: comprobarlos al programar E7.4-a.
- **Más adelante:** con el registro (E12.1) se puede ver cuál explica mejor y dejarlo de principal.
- **Privacidad (supuesto):** se envían el mercado, las medidas y la pregunta; nunca claves ni datos de la cuenta.

**Coste, comprobado el 2026-12-20** en la [lista de modelos](https://openrouter.ai/api/v1/models), en USD por millón de
tokens (entrada / salida):

| Modelo | Precio |
|---|---|
| `deepseek/deepseek-v4-flash` | 0,09 / 0,18 |
| `deepseek/deepseek-v4-pro` | 0,88 / 1,51 |
| `qwen/qwen3.7-flash` | 0,03 / 0,13 |
| Gratuitos (`:free`) | Ninguno de DeepSeek ni de Qwen; sí de otros, como `google/gemma-4-31b-it:free` o `z-ai/glm-5.3:free` |

- Con V4 Flash, 1.000 preguntas de unos 4.000 tokens de entrada y 800 de salida **(supuesto)** cuestan unos 0,50 USD.
- Los gratuitos tienen [un cupo](https://openrouter.ai/pricing) de 20 peticiones por minuto y 50 al día (1.000 al día
  si se han comprado al menos 10 USD de crédito). El cupo es de la cuenta, no del modelo: pasar a otro gratuito **no**
  lo esquiva.

## Decisiones que faltan
| Pregunta | Opciones | Recomendación |
|---|---|---|
| ¿Chat de pago mínimo o gratuito? | DeepSeek V4 Flash con Qwen de reserva (céntimos), o un modelo `:free` (50 peticiones al día) | DeepSeek V4 Flash con Qwen, con poco saldo prepagado en OpenRouter |
| ¿Dónde se ejecuta? | En el equipo de Miguel, o en un servidor para otros usuarios | En tu equipo primero; el acceso con Supabase (E7.8) antes de abrirlo a otros |

## Orden propuesto
1. Gráfico con velas en vivo (E7.2).
2. Líneas de la operación y ficha de riesgo (E7.3 en parte): útil sin modelo de lenguaje.
3. Dibujos automáticos de tendencia, zonas y barridas (E7.3).
4. Chat (E7.4 y E7.5).
5. Acceso, novedades y prueba con Miguel (E7.6 a E7.9).

**Criterio de paso (propuesto):** Miguel lo usa y, antes de cada operación, sabe cuánto arriesga y
cuánto le cuesta sin calcularlo a mano. Sustituye al de «entender cada entrada».
