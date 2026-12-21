# 1. Visión general

## Objetivo
Rentabilidad con **seguimiento de tendencia en varios mercados reales** (DEC-057), y una app, Zentora, que muestre
esos mercados y, solo como guía, los índices sintéticos (DEC-065). Si funciona, se abre a los traders que Miguel acepte.

## Visión: Zentora
Un **gráfico de velas con un chat al lado**, donde **Nexa**, el agente de IA, guía al trader (DEC-047). **No predice
entradas**: explica lo que se ve, lo dibuja y, antes de una operación que propone el usuario, muestra cuánto
arriesga y cuánto cuesta. No opera solo (DEC-043).

**A la larga** (DEC-064): guía, registro de lo que hace el trader, propuestas con probabilidad y riesgo, y automático
solo si las propuestas ganan en datos que no vieron. Pasos en el
[Plan](08-plan-de-trabajo.md#etapa-12--de-la-guía-al-automático). Diseño en [Diseño de Zentora](11-diseno-zentora.md).

## Qué se ha medido
Ninguna prueba ha dado ventaja: los índices sintéticos ([archivo](archivo/sinteticos/README.md)),
[BTC](12-btc-binance.md) y la [tendencia en 13 mercados](13-tendencia-multiactivo.md).

## Qué NO hace
- No garantiza ganancias.
- No opera en cuenta real salvo que se cambie la configuración a propósito.
- No necesita que pegues tu token ni tu contraseña en ningún chat.

## Tecnología
- **Python 3.11** o superior para Nexa y **Next.js** para la app.
- **Velas en vivo:** API pública de Deriv, sin token. No incluye el petróleo.
- **Dónde se ejecuta:** en tu ordenador.

## Avisos importantes
- Operar con apalancamiento puede perder más de lo previsto.
- Los resultados del backtest no garantizan resultados futuros.
