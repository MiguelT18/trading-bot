// Cómo se dibuja el precio: lo elige el trader y se recuerda en este navegador (E7.35).
export const ASPECTOS = [
  ["velas", "Velas"], ["rellenas", "Velas rellenas"], ["barras", "Barras"], ["linea", "Línea"], ["area", "Área"],
] as const;
export type Aspecto = (typeof ASPECTOS)[number][0];

export const esAspecto = (valor: unknown): valor is Aspecto => ASPECTOS.some(([clave]) => clave === valor);
