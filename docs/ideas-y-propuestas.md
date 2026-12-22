# Ideas y propuestas

Lista viva de ideas. Cada idea avanza por estos estados:
`Propuesta` → `En análisis` → `Aprobada` / `Descartada` → `Implementada`.

| Código | Fecha | Idea | Propuesta por | Estado | Enlaces |
|---|---|---|---|---|---|
| IDEA-001 | 2026-11-30 | Añadir un modelo de IA para afinar las señales | Miguel | Aprobada (fase 2) | [Filtro de IA](05-filtro-ia.md), DEC-004 |
| IDEA-002 | 2026-11-30 | Alertas por Telegram | Claude | Descartada (sustituida por IDEA-004) | DEC-008 |
| IDEA-003 | 2026-11-30 | Ejecutar el bot 24/7 en un servidor (VPS) | Claude | Propuesta (tras la fase 4) | [Visión general](01-vision-general.md) |
| IDEA-004 | 2026-11-30 | Alertas como notificación push al celular (ntfy) en lugar de Telegram | Miguel | Aprobada | DEC-008, [Modos](04-modos-de-funcionamiento.md) |
| IDEA-005 | 2026-11-30 | Panel web (dashboard) para ver y controlar el bot desde el navegador | Miguel | Propuesta (fase 2) | Ver detalle |
| IDEA-006 | 2026-11-30 | Ajustar las reglas con capturas de operaciones antiguas de Miguel | Claude | Cerrada (DEC-057) | Ver detalle |
| IDEA-007 | 2026-11-30 | Que el bot aprenda de sus errores: revisar cada pérdida y no repetirla | Miguel | Propuesta (fase 2, con la IA) | Ver detalle, [Filtro de IA](05-filtro-ia.md) |
| IDEA-008 | 2026-11-30 | Vender el bot en el futuro y que se adapte a la forma de operar de cada usuario | Miguel | Propuesta (después de la fase 5) | Ver detalle |
| IDEA-009 | 2026-11-30 | Medir la tendencia y su fuerza con fórmulas calibradas con lo que ve Miguel | Miguel | Cerrada (DEC-057) | DEC-020, ver detalle |
| IDEA-010 | 2026-12-02 | Revisión a ciegas solo con BOOM500, en momentos al azar y con 7 temporalidades | Miguel | Cerrada (DEC-057) | DEC-021, ver detalle |
| IDEA-011 | 2026-12-18 | Aprendizaje por refuerzo de vez en cuando, además del filtro de IA | Miguel | Aprobada como experimento (etapa 3) | DEC-026, [Filtro de IA](05-filtro-ia.md#aprendizaje-por-refuerzo) |
| IDEA-012 | 2026-12-18 | Estilo largo plazo: entradas que se mantienen varios días | Miguel | Aprobada (etapa 5) | DEC-026, [Plan de trabajo](08-plan-de-trabajo.md) |
| IDEA-013 | 2026-12-18 | Agentes en ciclo continuo con Scrum, Kanban y un revisor | Miguel | Aprobada | DEC-029, [Proceso de trabajo](10-proceso-de-trabajo.md) |
| IDEA-014 | 2026-12-18 | Zentora: gráfico de velas propio (motor en C++) con chat de IA al lado que explica y dibuja cada entrada en tiempo real | Miguel | Aprobada (etapa 7) | DEC-030, [Visión general](01-vision-general.md#visión-zentora) |
| IDEA-015 | 2026-12-18 | Notas de versión en la app para que los usuarios sepan de cada cambio | Miguel | Aprobada (E4.7 y E7.7) | DEC-033, ver detalle |
| IDEA-016 | 2026-12-18 | Acceso privado a Zentora con Supabase y solicitud de acceso | Miguel | Aprobada (E7.8 a E7.10) | DEC-034, ver detalle |
| IDEA-017 | 2026-12-19 | Noticias y posts de X (Twitter) como señal para BTC | Miguel | Propuesta (fase de noticias, tras E8.11) | Ver detalle, [BTC en Binance](12-btc-binance.md) |
| IDEA-018 | 2026-12-19 | Análisis fundamental general para cualquier activo en Nexa | Miguel | Aprobada (después de BTC) | DEC-051, ver detalle |
| IDEA-019 | 2026-12-20 | Nexa guía al trader y, a la larga, propone operaciones con una probabilidad y opera sola | Miguel | Aprobada (etapas 7 y 12) | DEC-064, [Plan](08-plan-de-trabajo.md#etapa-12--de-la-guía-al-automático) |
| IDEA-020 | 2026-12-20 | Cesta de mercados con sintéticos, cripto e Interactive Brokers | Miguel | Aprobada (E7.11 a E7.13) | DEC-065 |

## Detalle

### IDEA-001 · Filtro de IA
- **Qué:** un modelo que puntúe cada señal y descarte las de baja calidad.
- **Análisis:** factible con LightGBM. Riesgo: al ser índices aleatorios, puede no aportar ventaja.
- **Cómo se mide:** comparación con datos no vistos, estrategia sola vs estrategia + IA.

### IDEA-002 · Alertas por Telegram
- **Qué:** recibir las señales en el móvil por Telegram.
- **Descartada:** Miguel prefiere notificaciones directas al celular (IDEA-004).

### IDEA-004 · Notificaciones push con ntfy
- **Qué:** el bot envía cada aviso a la app ntfy del celular como notificación.
- **Por qué ntfy:** gratuito, no requiere cuenta ni crear un bot, y funciona en Android e iOS.
- **Precaución:** el nombre del tema hace de contraseña; debe ser largo y secreto (va en `.env`).

### IDEA-005 · Panel web (dashboard)
- **Qué:** una página en el navegador para ver el estado del bot (tendencia de cada índice,
  señales, operaciones abiertas, resultado del día) y, más adelante, botones para pausar el bot
  o cambiar de modo.
- **Recomendación:** empezar solo con la terminal, porque es más simple y tiene menos cosas que
  puedan fallar, y con las notificaciones de ntfy ya se sabe lo importante. El panel se añadiría
  en la fase 2, primero solo de lectura (ver) y después con controles.
- **Pendiente:** aprobación de Miguel.

### IDEA-003 · Servidor 24/7
- **Qué:** un VPS (~5 USD/mes) para que el bot no dependa de tener el ordenador encendido.
- **Cuándo:** solo después de validar el bot en demo.

### IDEA-006 · Ajustar las reglas con capturas de operaciones antiguas
- **Qué:** Miguel comparte capturas de gráficos con sus dibujos para comparar lo que marcaba él
  con lo que marca el bot (swings, liquidez, barridas).
- **Pendiente:** que Miguel las tenga disponibles. Es opcional.

### IDEA-007 · Aprender de los errores
- **Qué:** que el bot opere de forma parecida a un humano y, cuando se equivoque en una entrada,
  analice dónde y por qué falló y qué **no** hacer la próxima vez, para reducir pérdidas.
- **Cómo se haría (propuesta):**
  1. **Diario de operaciones:** cada operación se guarda con todo su contexto (tendencia,
     liquidez, barrida, variante de entrada, resultado).
  2. **Revisión de cada pérdida:** un modelo de lenguaje (por ejemplo, Claude) recibe el gráfico
     y los datos de la operación perdida y escribe por qué falló y qué evitar. Esas conclusiones
     se guardan en un **diario de lecciones**.
  3. **Uso de las lecciones:** antes de cada entrada se consultan las lecciones parecidas, y el
     filtro de IA (IDEA-001) se **reentrena** con las operaciones nuevas, ganadoras y perdedoras.
  4. **Control:** el bot **nunca cambia sus reglas solo**. Cada lección que implique cambiar una
     regla se propone a Miguel; si la aprueba, el backtest confirma que mejora antes de aplicarla.
- **Por qué con control:** con pocas operaciones es fácil sacar conclusiones falsas de la mala
  suerte (en índices aleatorios, una pérdida puede no tener una causa). El backtest separa las
  lecciones útiles de las que solo encajan con el pasado.
- **Coste:** la revisión con un modelo de lenguaje tiene un pequeño coste por operación revisada.

### IDEA-008 · Comercializar el bot y adaptarlo a cada usuario
- **Qué:** si el bot funciona bien, venderlo u ofrecerlo a otros traders, y que se adapte a la
  forma de operar de cada uno.
- **Cómo se haría (propuesta):**
  1. **Adaptación por configuración:** cada usuario elige índices, temporalidades, variantes de
     entrada y nivel de riesgo (la base ya está en `config.yaml`).
  2. **Adaptación con IA (más adelante):** aprender del historial de operaciones del usuario para
     proponerle sus propios parámetros.
  3. **Modelo de negocio posible:** suscripción, o comisiones mediante el programa de
     aplicaciones de Deriv (*markup* sobre las operaciones de los usuarios de la app).
- **Requisitos antes de plantearlo:** resultados sólidos durante meses (primero en demo y luego
  en real), aspectos legales y regulatorios de vender software de trading en cada país, términos
  de Deriv, soporte y seguridad de las cuentas de los usuarios.
- **Cuándo:** solo después de la fase 5.

### IDEA-009 · Tendencia y fuerza como las ve Miguel
- **Qué:** sustituir la regla de los dos últimos giros por medidas sobre una ventana de N velas:
  - Dirección y fuerza: `F = (cierre_final - cierre_inicial) / (rango_típico * raíz(N - 1))`.
  - Limpieza: `ER = |cierre_final - cierre_inicial| / suma de |cambios entre cierres|`.
  - Rectitud: `R²` de la recta de mínimos cuadrados sobre los cierres.
- **Calibración:** Miguel etiqueta gráficos (alcista, bajista o lateral, y fuerza de 1 a 3); N y
  los umbrales se ajustan con el 70 % y se mide el acuerdo con el 30 % restante.
- **Primera prueba (ocho operaciones comentadas, N = 30 en 1D y 4H, 48 en 30m):** coincide en
  1D y en los casos laterales; discrepa en algunos de 4H y 30m, probablemente por la ventana.
- **Programado:** `nexa/analisis/medidas.py` y `nexa/laboratorio/calibracion.py`. La estrategia aún
  **no** las usa: primero hay que ver cuánto coinciden con sus marcas.
- **Límite:** parecerse a lo que ve Miguel no implica ganar; después hay que probarlo con datos nuevos.

### IDEA-010 · Revisión a ciegas de un solo activo
- **Qué:** centrarse en BOOM500. La revisión muestra **momentos al azar** (separados al menos 1 día),
  no entradas, y Miguel marca tendencia, fuerza y una descripción libre en 1D, 4H, 1H, 30m, 15m, 5m y 1m. Ya no hay decisión
  Entraría/Dudo/No ni `soluciones.csv`.
- **Por qué:** cada índice se comporta distinto; con un activo y 60 días habría pocas entradas, y
  los momentos al azar dan muchas marcas por temporalidad para calibrar las fórmulas.
- **Límite:** ya no mide si su criterio separa entradas buenas de malas; eso se comprueba aparte
  con el backtest.

### IDEA-011 · Aprendizaje por refuerzo
- **Qué:** además del filtro de aprendizaje automático, un agente que aprende por refuerzo.
- **Análisis:** en índices generados al azar se sobreajusta con facilidad; por eso solo decide
  dentro de la operación o el tamaño del lote, y solo entra si mejora al filtro en meses no vistos.

### IDEA-012 · Estilo largo plazo
- **Qué:** buscar entradas ganadoras y mantenerlas (holdear) varios días, como Miguel operaba
  últimamente. El usuario elige el estilo en su perfil.
- **Análisis:** salen pocas operaciones al año, así que hacen falta varios años de datos, y el
  swap de MT5 de cada noche pesa en el resultado.

### IDEA-013 · Agentes en ciclo continuo
- **Qué:** dejar a los agentes trabajando solos, tarea tras tarea, con sprints, un tablero Kanban
  y otro agente que revisa cada entregable y decide si se optimiza, se ajusta o se sigue.
- **Límite:** paran y avisan a Miguel en cada criterio de paso de etapa y ante cualquier paso
  que no se pueda deshacer.

### IDEA-014 · Zentora: gráfico de velas con chat de IA
- **Qué:** una interfaz con un gráfico de velas, solo con los activos que opera el agente, y un
  chat al lado. La IA explica el porqué de cada entrada y lo marca con herramientas de dibujo a
  medida que lo explica, y guía al trader cuando pregunta.
- **Cambio (DEC-044):** se hace en el navegador con Lightweight Charts en vez del motor propio en C++. DEC-069 lo confirma: no habrá motor propio, sino una capa de Zentora sobre la librería.
- **Motor de velas propio en C++ (descartado):** elección de Miguel. Da control total y rendimiento; a cambio,
  es mucho más trabajo que usar una librería de gráficos existente. El diseño (E7.1) define cómo
  se muestra (escritorio o navegador con WebAssembly).
- **Base que se prepara antes:** la explicación de cada señal se guarda como pasos con lo que
  hay que dibujar (E4.2), para que el gráfico la pinte sin rehacer el agente.

### IDEA-015 · Notas de versión para los usuarios
- **Qué:** cada versión nueva se anuncia al usuario con lo que cambia, sacado del
  [CHANGELOG](../CHANGELOG.md).
- **Cómo:** desde la etapa 4, un aviso por ntfy al arrancar una versión nueva (E4.7); en Zentora,
  un panel «Novedades» que se abre solo con lo nuevo tras actualizar y marca lo no leído (E7.7).
- **Consecuencia:** el CHANGELOG se escribe para el usuario, en lenguaje claro (AGENTS.md).

### IDEA-016 · Acceso privado a Zentora
- **Qué:** Zentora solo tiene «Iniciar sesión» con usuario y contraseña, con Supabase. No hay
  registro libre: quien quiera usarla envía su nombre completo y su correo, y Miguel decide si es
  un perfil que conviene a la empresa.
- **Alta:** a cada persona aceptada se le genera al azar un usuario como `e136928` y una
  contraseña como `UdDX-633` (E7.10).
- **Seguridad (DEC-035):** cada persona recibe su propia contraseña aleatoria, que no tiene que
  cambiar; como tiene unos 33 bits, el inicio de sesión se bloquea un rato tras varios fallos.

### IDEA-017 · Noticias y posts de X para BTC
- **Qué:** que Nexa lea noticias y los últimos posts de X (Twitter) que puedan mover el precio de BTC y lo use
  como señal, además del calendario macro (E8.9).
- **Cómo probarlo:** hace falta un histórico con la hora exacta de cada noticia o post, para medirlo igual que el
  resto (walk-forward y contra el azar), sin mirar el futuro.
- **Fuente:** la API oficial de X (de pago) o un proveedor de datos con licencia. **No** se hará scraping de X,
  que va contra sus términos. No se contrata nada sin que Miguel lo apruebe.
- **Cuándo:** después de medir los datos de Binance y el calendario macro (E8.8 a E8.11).

### IDEA-018 · Análisis fundamental para cualquier activo
- **Qué:** una estructura común en Nexa con piezas distintas para cada tipo de activo, porque lo que mueve el
  precio cambia de uno a otro.
- **Común a todos:** el calendario macro (Fed, inflación, empleo; E8.9) y las noticias generales, leídas y
  resumidas por un modelo de lenguaje.
- **Por tipo de activo:** cripto (funding, interés abierto, flujos de exchanges), forex (tipos de interés y datos
  de cada país), oro (dólar, tipos reales, riesgo geopolítico) y acciones (resultados y balances). Boom y Crash
  no aplican: son sintéticos.
- **Dos usos:** (1) explicar el contexto en Zentora («hoy hay IPC, cuidado»), que sirve para cualquier activo y
  puede ir pronto; (2) decidir entradas, que se prueba activo por activo con el laboratorio, como BTC.
- **Cuándo:** se hace genérico después de terminar BTC (E8.8 a E8.11) y solo si allí aporta.

## Preguntas pendientes
Están en [Estado del proyecto](estado.md).
