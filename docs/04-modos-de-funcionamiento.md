# 4. Modos de funcionamiento

Se elige con una línea en `config/config.yaml`: `modo: alertas` o `modo: automatico`.

## Modo alertas
- Vigila el mercado y avisa cuando hay una señal. **No abre operaciones.**
- No necesita token (los precios de Deriv son públicos).
- Canales: pantalla, archivo de log y **notificaciones push al celular con ntfy** (DEC-008).
- **ntfy:** app gratuita para Android e iOS. El bot envía cada señal a un "tema" (topic) privado
  y llega al celular como una notificación normal, sin cuentas ni bots intermedios.
  - El nombre del tema funciona como una contraseña: tiene que ser largo y difícil de adivinar
    (p. ej. `miguel-bot-8f3k2x9q`). Se guarda en `.env`, no en el código.
  - Prioridad alta para las señales y las operaciones cerradas; prioridad normal para los avisos
    del sistema (arranque, reconexión, límite diario alcanzado).
- Ejemplo de aviso:
  `[13:25] CRASH1000 · Tendencia ALCISTA · Señal de COMPRA · Nota IA: 72/100`

  En modo automático también avisa al celular cuando abre o cierra una operación y cuando
  se alcanza el límite de pérdida diaria.

## Modo automático
- Además de avisar, abre la operación con stop loss y take profit y la cierra si cambia la tendencia.
- Necesita el token de Deriv en `.env`.
- Aplica todas las reglas de [gestión de riesgo](03-gestion-de-riesgo.md).
- Al arrancar, revisa si ya hay operaciones abiertas (por ejemplo, después de un corte de
  conexión) para no duplicarlas.
- Se reconecta solo si se corta Internet.
- Guarda cada operación en `resultados/operaciones.csv`.

## Recomendación de uso
1. Primero, **alertas** durante 1-2 semanas, comparando los avisos con tu criterio.
2. Después, **automático en demo** durante 1-2 semanas.
3. Solo entonces, valorar dinero real.
