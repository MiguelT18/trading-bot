// Las preguntas sugeridas al empezar: cortas y propias de cada mercado.
const METALES: Record<string, string> = { XAUUSD: "el oro", XAGUSD: "la plata" };
const CRIPTO: Record<string, string> = { BTCUSD: "BTC", ETHUSD: "ETH" };
const INDICES = ["US SP 500", "US Tech 100", "Germany 40", "Japan 225"];
const SINTETICO = /^(Volatility|Boom|Crash|Jump|Range Break|Step) /;

export function sugerencias(mercado: string | undefined): string[] {
  const entrada = "¿Dónde entro?";
  const tendencia = "¿Hay tendencia?";
  if (!mercado) return [entrada, tendencia];
  if (SINTETICO.test(mercado)) {
    const propia = /^(Boom|Crash) /.test(mercado) ? "¿Cómo son los spikes?" : "¿Cómo se mueve?";
    return [entrada, propia, tendencia];
  }
  if (mercado in CRIPTO) return [entrada, `Noticias de ${CRIPTO[mercado]}`, tendencia, "Zonas clave"];
  if (mercado in METALES) return [entrada, `¿Qué mueve ${METALES[mercado]}?`, "Próximos datos", tendencia];
  if (INDICES.includes(mercado)) return [entrada, "Noticias de hoy", "Próximos datos", tendencia];
  return [entrada, `Noticias del ${mercado.slice(0, 3)}`, "Próximos datos", tendencia];
}
