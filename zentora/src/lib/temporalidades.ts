// Las temporalidades por grupos y las favoritas que se dejan a mano en escritorio (E7.34).
export const FAVORITAS_INICIALES = ["5m", "15m", "1H", "4H"];

const GRUPOS = [["Minutos", /m$/], ["Horas", /H$/], ["Días", /D$/]] as const;

export const agrupar = (lista: string[]) =>
  GRUPOS.map(([nombre, forma]) => ({ nombre, valores: lista.filter((t) => forma.test(t)) })).filter((g) => g.valores.length > 0);

/** Siempre de menor a mayor: el orden en que las da Nexa, no en el que se marcaron. */
export const ordenadas = (favoritas: string[], lista: string[]) => lista.filter((t) => favoritas.includes(t));

export const alternar = (favoritas: string[], temporalidad: string) =>
  favoritas.includes(temporalidad) ? favoritas.filter((f) => f !== temporalidad) : [...favoritas, temporalidad];

export const sonFavoritas = (valor: unknown) => Array.isArray(valor) && valor.every((t) => typeof t === "string");
