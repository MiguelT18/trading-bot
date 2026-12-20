# 11. Diseño de Zentora (E7.1)

> Aprobado para empezar por Miguel el 2026-12-19, en el navegador (DEC-044). Lo marcado **(supuesto)** no está confirmado.

## Qué es
**Zentora** es la app: un gráfico de velas de los índices Boom y Crash con un chat al lado, donde responde
**Nexa**, el agente de IA (DEC-047). **Guía, no predice**
(DEC-042): explica lo que se ve y, antes de una operación que propone el usuario, muestra cuánto
arriesga y cuánto cuesta. **No abre, cambia ni cierra operaciones** (DEC-043).

## Qué no hace
- No propone entradas, no puntúa probabilidades y no avisa de spikes: no hay ventaja demostrada
  (E1.9 y E1.14, en [Estrategia](02-estrategia.md)).
- No usa la contraseña de MT5 ni el token de Deriv en la primera versión: las velas en vivo salen de
  la API pública **(supuesto: también en vivo, no solo el historial)**.

## Pantallas
| Pantalla | Contenido |
|---|---|
| Iniciar sesión | Usuario y contraseña (DEC-034, E7.8) |
| Gráfico | Índice, temporalidad (1m, 5m, 15m, 30m, 1H, 4H, 1D), velas en vivo, zoom y desplazamiento. A la derecha, el chat |
| Mi operación | Sobre el gráfico: líneas de entrada, stop y objetivo que el usuario arrastra, y la ficha de riesgo |
| Novedades | Notas de cada versión (E7.7) |

## Ficha de riesgo
Al colocar entrada, stop, objetivo y lote muestra, calculado por el programa (nunca por el chat):
- pérdida en USD si salta el stop, con spread, y si pasa de los límites (2 USD por operación, DEC-037;
  1 % del saldo al día, DEC-019, con el saldo que escriba el usuario);
- coste del spread y swap por cada noche abierta;
- lote mínimo del índice y el lote máximo que respeta el límite;
- ganancia si llega al objetivo y relación con la pérdida;
- aviso: un spike o un hueco puede saltarse el stop y perder más de lo calculado.

Hacen falta el spread, el contrato, el lote y el swap de los 6 índices; hoy `config.yaml` solo tiene
los de BOOM500. Mientras falten, la ficha de los otros índices dice que no puede calcular.

## Nexa, la guía en el chat
- **Explica** lo visible: tendencia medida en 1H y 15m, zonas de liquidez, barridas y spikes pasados,
  y lo dibuja mientras lo cuenta (E7.3 y E7.4).
- **Responde** preguntas sobre el gráfico y sobre la ficha (E7.5).
- **Recuerda** lo medido cuando venga al caso: la probabilidad de spike por vela no cambió con las
  zonas, las barridas ni el tiempo desde el último spike.
- **Reglas:** nunca dice que comprar o vender tenga ventaja; los números salen del programa, no del
  modelo de lenguaje; si no tiene el dato, lo dice.

### Dibujos automáticos (E7.3)
`nexa/analisis/dibujos.py` los calcula y `/api/dibujos` los entrega como datos; la app los pinta y se pueden ocultar.
- **Zonas:** las 3 de liquidez más cercanas bajo los mínimos y sobre los máximos, en la temporalidad del gráfico.
- **Barridas:** las 10 últimas de cada lado, como flechas.
- **Tendencia:** la fuerza de 1H y 15m (DEC-024).
- Solo cuentan las velas cerradas: la última de Deriv, en formación, se descarta siempre. Los parámetros se ajustaron con BOOM500; en los otros índices son un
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

## Decisiones que faltan
| Pregunta | Opciones | Recomendación |
|---|---|---|
| ¿Qué modelo de lenguaje? | Claude por API (de pago por uso) u otro, también local | Claude por API **(supuesto)**; el coste se estima antes de E7.4 |
| ¿Dónde se ejecuta? | En el equipo de Miguel, o en un servidor para otros usuarios | En tu equipo primero; el acceso con Supabase (E7.8) antes de abrirlo a otros |

## Orden propuesto
1. Gráfico con velas en vivo (E7.2).
2. Líneas de la operación y ficha de riesgo (E7.3 en parte): útil sin modelo de lenguaje.
3. Dibujos automáticos de tendencia, zonas y barridas (E7.3).
4. Chat (E7.4 y E7.5).
5. Acceso, novedades y prueba con Miguel (E7.6 a E7.9).

**Criterio de paso (propuesto):** Miguel lo usa y, antes de cada operación, sabe cuánto arriesga y
cuánto le cuesta sin calcularlo a mano. Sustituye al de «entender cada entrada».
