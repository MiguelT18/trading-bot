// El formato de las cifras de toda la app: español, con los decimales que tenga cada mercado.
const formatos = new Map<number, Intl.NumberFormat>();

function formato(decimales: number) {
  let hecho = formatos.get(decimales);
  if (!hecho) {
    hecho = new Intl.NumberFormat("es-ES", {
      minimumFractionDigits: decimales,
      maximumFractionDigits: decimales,
      useGrouping: "always", // Sin esto, «1234» no llevaría punto de millar.
    });
    formatos.set(decimales, hecho);
  }
  return hecho;
}

export const precio = (valor: number, decimales: number) => formato(decimales).format(valor);
export const usd = (valor: number) => `${formato(2).format(valor)} USD`;
