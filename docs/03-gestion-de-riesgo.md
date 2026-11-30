# 3. Gestión de riesgo

Perfil elegido: **prudente**. Todos los valores se cambian en `config/config.yaml`.

| Regla | Valor inicial | Qué hace |
|---|---|---|
| Stake por operación | 1 USD | Importe arriesgado; con multiplicadores es la pérdida máxima por operación |
| Multiplicador | El más bajo permitido | Menos exposición al movimiento del precio |
| Stop loss | 0,50 USD | Cierra la operación si pierde esa cantidad |
| Take profit | 1,00 USD | Cierra la operación si gana esa cantidad (relación 1:2) |
| Operaciones abiertas | máx. 1 en total | Nunca hay más de una operación a la vez |
| Pérdida diaria máxima | 5 USD | Al alcanzarla, el bot deja de operar hasta el día siguiente (UTC) |
| Operaciones por día | máx. 15 | Evita sobreoperar |
| Pausa por racha | 3 pérdidas seguidas → 60 min | Corta las rachas malas |
| Solo demo | Activado | Si el token es de cuenta real (no empieza por `VRTC`), no opera |

## Nota sobre los spikes
En un spike, el precio puede saltar más allá del stop loss y la operación puede cerrarse con
una pérdida mayor de 0,50 USD. **Nunca supera el stake (1 USD)**. El backtest lo simula de forma
conservadora.

## Seguridad del token
- El token se guarda en el archivo `.env`, en tu ordenador, y está excluido de Git.
- Se crea desde la **cuenta demo**, solo con los permisos **Read** y **Trade**.
- Nunca se pega en un chat ni se comparte.
