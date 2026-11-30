# 4. Modos de funcionamiento

Se elige con una línea en `config/config.yaml`: `modo: alertas` o `modo: automatico`.

## Modo alertas
- Vigila el mercado y avisa cuando hay una señal. **No abre operaciones.**
- No necesita token (los precios de Deriv son públicos).
- Canales: pantalla y archivo de log. **Telegram** es opcional (pendiente de confirmar con Miguel).
- Ejemplo de aviso:
  `[13:25] CRASH1000 · Tendencia ALCISTA · Señal de COMPRA · Nota IA: 72/100`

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
