// Cómo se presenta cada mercado en la lista: su nombre corriente y su grupo. La lista la manda la API.
export const GRUPOS = ["Criptomonedas", "Metales", "Divisas", "Índices", "Otros"] as const;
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

export const fichaMercado = (nombre: string): { descripcion: string; grupo: Grupo } => {
  const [descripcion, grupo] = FICHAS[nombre] ?? ["", "Otros"];
  return { descripcion, grupo };
};
