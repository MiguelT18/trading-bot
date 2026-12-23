// Cómo se presenta cada mercado en la lista: su nombre, su pestaña y su grupo. La lista la manda la API.
export const PESTANAS = [
  ["sinteticos", "Sintéticos"], ["cripto", "Criptomonedas"], ["divisas", "Divisas"], ["metales", "Metales"],
  ["indices", "Índices bursátiles"],
] as const;
export type Pestana = (typeof PESTANAS)[number][0];
export const GRUPOS = [
  "Volatilidad", "Volatilidad cada segundo", "Boom", "Crash", "Saltos", "Ruptura de rango", "Escalones",
  "Principales", "Pares principales", "Oro y plata", "Estados Unidos", "Europa", "Asia", "Otros",
] as const;
export type Grupo = (typeof GRUPOS)[number];
export type PrecioMercado = { mercado: string; precio: number | null; anterior: number | null; pendiente: boolean };
/** `titulo` es lo que se lee; el nombre interno no cambia, para no perder dibujos ni operaciones guardadas. */
export type FichaMercado = { titulo: string; descripcion: string; grupo: Grupo; pestana: Pestana };

const REALES: Record<string, [string, Grupo, Pestana]> = {
  BTCUSD: ["Bitcoin", "Principales", "cripto"],
  ETHUSD: ["Ethereum", "Principales", "cripto"],
  XAUUSD: ["Oro", "Oro y plata", "metales"],
  XAGUSD: ["Plata", "Oro y plata", "metales"],
  EURUSD: ["Euro / dólar", "Pares principales", "divisas"],
  USDJPY: ["Dólar / yen", "Pares principales", "divisas"],
  GBPUSD: ["Libra / dólar", "Pares principales", "divisas"],
  AUDUSD: ["Dólar australiano / dólar", "Pares principales", "divisas"],
  "US SP 500": ["500 grandes de EE. UU.", "Estados Unidos", "indices"],
  "US Tech 100": ["Tecnológicas de EE. UU.", "Estados Unidos", "indices"],
  "Germany 40": ["Bolsa de Alemania", "Europa", "indices"],
  "Japan 225": ["Bolsa de Japón", "Asia", "indices"],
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

// Los sintéticos de Deriv: su familia y su número. Con nombre traducido, el oficial va debajo.
type Sintetico = [RegExp, (n: number, rapido: boolean) => Omit<FichaMercado, "pestana">, (n: string) => string];
const SINTETICOS: Sintetico[] = [
  [
    /^Volatility (\d+)( \(1s\))?$/,
    (n, rapido) => ({
      titulo: `Volatilidad ${n}${rapido ? " · cada segundo" : ""}`,
      descripcion: `Volatility ${n}${rapido ? " (1s)" : ""}`,
      grupo: rapido ? "Volatilidad cada segundo" : "Volatilidad",
    }),
    (nombre) => nombre.replace("Volatility", "Vol"),
  ],
  [
    /^Boom (\d+)$/,
    (n) => ({ titulo: `Boom ${n}`, descripcion: `Salta hacia arriba cada ${n} ticks de media`, grupo: "Boom" }),
    (nombre) => nombre,
  ],
  [
    /^Crash (\d+)$/,
    (n) => ({ titulo: `Crash ${n}`, descripcion: `Cae de golpe cada ${n} ticks de media`, grupo: "Crash" }),
    (nombre) => nombre,
  ],
  [
    /^Jump (\d+)$/,
    (n) => ({ titulo: `Saltos ${n}`, descripcion: `Jump ${n}`, grupo: "Saltos" }),
    (nombre) => nombre.replace("Jump", "Saltos"),
  ],
  [
    /^Range Break (\d+)$/,
    (n) => ({ titulo: `Ruptura de rango ${n}`, descripcion: `Range Break ${n}`, grupo: "Ruptura de rango" }),
    (nombre) => nombre.replace("Range Break", "Rango"),
  ],
  [
    /^Step (\d+)$/,
    (n) => ({ titulo: `Escalón ${n}`, descripcion: `Step ${n}`, grupo: "Escalones" }),
    (nombre) => nombre.replace("Step", "Escalón"),
  ],
];

export const fichaMercado = (nombre: string): FichaMercado => {
  for (const [forma, describe] of SINTETICOS) {
    const partes = forma.exec(nombre);
    if (partes) return { ...describe(Number(partes[1]), Boolean(partes[2])), pestana: "sinteticos" };
  }
  const [descripcion, grupo, pestana] = REALES[nombre] ?? ["", "Otros", "indices"];
  return { titulo: nombre, descripcion, grupo, pestana };
};

/** El nombre del botón en pantallas estrechas: recortado, «Volatility 100» se confundiría con «Volatility 10». */
export const nombreCorto = (nombre: string) => {
  for (const [forma, , corto] of SINTETICOS) if (forma.test(nombre)) return corto(nombre);
  return nombre;
};

/** Con lo que se busca un mercado: el nombre oficial, el que se lee y su grupo. */
export const textoBuscable = (nombre: string) => {
  const { titulo, descripcion, grupo } = fichaMercado(nombre);
  return `${nombre} ${titulo} ${descripcion} ${grupo}`;
};
