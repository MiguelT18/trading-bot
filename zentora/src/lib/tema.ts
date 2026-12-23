// El gráfico pinta en un lienzo: lee los colores de las variables de globals.css.
export const color = (nombre: string) => getComputedStyle(document.documentElement).getPropertyValue(`--${nombre}`).trim();
