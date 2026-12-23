// Cómo se presenta cada mercado en la lista: su nombre corriente y su grupo. La lista la manda la API.
export const GRUPOS = [
  "Criptomonedas", "Metales", "Divisas", "Índices", "Volatilidad", "Boom", "Crash", "Jump", "Range Break", "Step", "Otros",
] as const;
export type Grupo = (typeof GRUPOS)[number];
export type PrecioMercado = { mercado: string; precio: number | null; anterior: number | null; pendiente: boolean };

const FICHAS: Record<string, [string, Grupo]> = {
  BTCUSD: ["Bitcoin", "Criptomonedas"],
  ETHUSD: ["Ethereum", "Criptomonedas"],
  XAUUSD: ["Oro", "Metales"],
  XAGUSD: ["Plata", "Metales"],
  EURUSD: ["Euro / dólar", "Divisas"],
  USDJPY: ["Dólar / yen", "Divisas"],
  GBPUSD: ["Libra / dólar", "Divisas"],
  AUDUSD: ["Dólar australiano / dólar", "Divisas"],
  "US SP 500": ["500 grandes de EE. UU.", "Índices"],
  "US Tech 100": ["Tecnológicas de EE. UU.", "Índices"],
  "Germany 40": ["Bolsa de Alemania", "Índices"],
  "Japan 225": ["Bolsa de Japón", "Índices"],
};

const CLAVE = "zentora-precios";
const VIGENCIA_MS = 10 * 60_000; // Más viejos confundirían: mejor «Cargando…».

/** Los últimos precios vistos, si son de hace poco. */
export function leerPrecios(texto: string | null, ahora: number): Record<string, PrecioMercado> {
  try {
    const { cuando, precios } = JSON.parse(texto ?? "null") ?? {};
    return ahora - cuando < VIGENCIA_MS && typeof precios === "object" && precios ? precios : {};
  } catch {
    return {};
  }
}

export const preciosGuardados = () => {
  try {
    return leerPrecios(localStorage.getItem(CLAVE), Date.now());
  } catch {
    return {}; // Sin almacén (bloqueado o al compilar).
  }
};

export const guardarPrecios = (precios: Record<string, PrecioMercado>) => {
  try {
    localStorage.setItem(CLAVE, JSON.stringify({ cuando: Date.now(), precios }));
  } catch {
    // Almacén lleno o bloqueado: solo no se recuerdan.
  }
};

// Los sintéticos de Deriv se describen por su nombre: la familia y su número.
const SINTETICOS: [RegExp, Grupo, (n: number, rapido: boolean) => string][] = [
  [/^Volatility (\d+)( \(1s\))?$/, "Volatilidad", (n, rapido) => `Volatilidad fija del ${n} %${rapido ? ", cada segundo" : ""}`],
  [/^Boom (\d+)$/, "Boom", (n) => `Salta hacia arriba cada ${n} ticks de media`],
  [/^Crash (\d+)$/, "Crash", (n) => `Cae de golpe cada ${n} ticks de media`],
  [/^Jump (\d+)$/, "Jump", (n) => `Saltos, con volatilidad del ${n} %`],
  [/^Range Break (\d+)$/, "Range Break", (n) => `Rompe el rango tras unos ${n} intentos`],
  [/^Step (\d+)$/, "Step", (n) => `Avanza a pasos de ${(n / 1000).toLocaleString("es-ES")}`],
];

/** El nombre del botón en pantallas estrechas: recortado, «Volatility 100» se confundiría con «Volatility 10». */
export const nombreCorto = (nombre: string) => nombre.replace("Volatility", "Vol").replace("Range Break", "Range");

export const fichaMercado = (nombre: string): { descripcion: string; grupo: Grupo } => {
  for (const [forma, grupo, describe] of SINTETICOS) {
    const partes = forma.exec(nombre);
    if (partes) return { descripcion: describe(Number(partes[1]), Boolean(partes[2])), grupo };
  }
  const [descripcion, grupo] = FICHAS[nombre] ?? ["", "Otros"];
  return { descripcion, grupo };
};

// Las pestañas de la lista: ninguna pasa de 13, para que sus precios quepan en el límite de Deriv.
export const PESTANAS = [
  ["reales", "Reales"], ["volatilidad", "Volatilidad"], ["boom", "Boom"], ["crash", "Crash"], ["otros", "Otros"],
] as const;
export const pestanaDe = (mercado: { grupo?: string } | undefined) => mercado?.grupo ?? "reales";
export const MAXIMO_PEDIDOS = 13;
