// El formato de las cifras de toda la app: español, con los decimales que tenga cada mercado.
import type { Ficha, Operacion } from "@/lib/api";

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

/** El cambio respecto a `anterior`: el texto con su signo y hacia dónde va, según lo que se ve ya redondeado. */
export function variacion(valor: number, anterior: number) {
  const por = Math.round(((valor - anterior) / anterior) * 10000) / 100;
  const sentido: "sube" | "baja" | "igual" = por > 0 ? "sube" : por < 0 ? "baja" : "igual";
  return { sentido, texto: `${por > 0 ? "+" : ""}${formato(2).format(por || 0)} %` };
}

/** Las ayudas de la ficha (E7.21): qué es cada cosa y cómo afecta a esta operación, con sus cifras. */
export const ayudaRelacion = ({ relacion, ganancia, perdida }: Ficha) =>
  "Compara lo que ganarías en el objetivo con lo que perderías en el stop." +
  (relacion === null || ganancia === null
    ? ""
    : ` Aquí, por cada 1 USD que arriesgas ganarías ${precio(relacion, 2)} (${usd(ganancia)} frente a ${usd(perdida)}).`);

export const ayudaSpread = ({ spread }: Ficha) =>
  "Es la diferencia entre el precio de compra y el de venta, y la pagas al abrir. " +
  `Aquí son como mínimo ${usd(spread)}, ya contados en las cifras de arriba; puede ser mayor.`;

export const ayudaSwap = ({ swap_noche }: Ficha) =>
  "Es lo que el bróker cobra o abona por cada noche que la operación sigue abierta. " +
  `Aquí ${swap_noche < 0 ? `cobrarías ${usd(-swap_noche)}` : `pagarías ${usd(swap_noche)}`} por noche, sin contar en las cifras de arriba.`;

/** Qué operación se va a quitar (E7.23). */
export function describirOperacion(operacion: Operacion, mercado: string, decimales: number) {
  const { entrada, stop, objetivo, lote } = operacion;
  const cifra = (texto: string, n: number) => (texto === "" ? "sin poner" : precio(Number(texto), n));
  const sentido = !entrada || !stop ? "Operación" : Number(stop) < Number(entrada) ? "Compra" : "Venta";
  return (
    `${sentido}${lote ? ` de ${cifra(lote, 2)} lotes` : ""} en ${mercado}: entrada ${cifra(entrada, decimales)}, ` +
    `stop ${cifra(stop, decimales)}${objetivo ? ` y objetivo ${cifra(objetivo, decimales)}` : ""}.`
  );
}
