// Pinta lo que explica el chat sobre niveles que Nexa calculó: resalta el paso, atenúa los anteriores y se desplaza.
import type {
  IChartApiBase,
  ISeriesApi,
  ISeriesPrimitive,
  ISeriesPrimitiveAxisView,
  Logical,
  LogicalRange,
  Time,
} from "lightweight-charts";

import { xDeHora } from "@/capa/posicion";
import type { DibujoChat, Vela } from "@/lib/api";
import { avance } from "@/lib/pasos";
import { color } from "@/lib/tema";
import { indiceDeHora } from "@/lib/trazos";

const TRAZO_MS = 220;
const DESTACADO_MS = 2500;
const ATENUADO = 0.25; // Los pasos anteriores, y sin rótulos: que no compitan con el que se explica.
const FUENTE = '600 12px "Figtree Variable", system-ui, sans-serif';
// Tipos cuya posición depende de una hora: el gráfico tiene que llevarla a la vista.
const CON_HORA = ["flecha", "tendencia", "velas", "barrida"];
const CON_SEGUNDO = ["zona", "tendencia", "velas", "barrida", "rango", "riesgo"];

type Pintado = DibujoChat & { inicio: number; antiguo: boolean };
const clave = (d: DibujoChat) => [d.tipo, d.nivel, d.etiqueta, d.hora, d.precio2].join("|");
const preciosDe = (d: DibujoChat) => [d.precio, d.precio2, d.precio3].filter((p) => p !== undefined);

export function crearDibujosChat(serie: ISeriesApi<"Candlestick">) {
  let grafico: IChartApiBase<Time> | undefined;
  let repintar = () => {};
  let dibujos: Pintado[] = [];
  let eje: ISeriesPrimitiveAxisView[] = [];
  let destacado: number | undefined;
  let base: LogicalRange | undefined; // La vista que había antes de desplazarse.
  let vueltaPintada = 0;
  let cuadro = 0;
  let espera = 0;
  let apagado: ReturnType<typeof setTimeout>;

  // Una pastilla con la etiqueta, centrada en (x, y).
  let mudo = false;
  function etiqueta(ctx: CanvasRenderingContext2D, texto: string, x: number, y: number) {
    if (mudo) return;
    const ancho = ctx.measureText(texto).width + 12;
    ctx.fillStyle = color("acento");
    ctx.beginPath();
    ctx.roundRect(x - ancho / 2, y - 9, ancho, 18, 4);
    ctx.fill();
    ctx.fillStyle = color("sobre-acento");
    ctx.fillText(texto, x, y + 1);
  }
  // A la izquierda: a la derecha están las etiquetas de las zonas y de la operación.
  const rotulo = (ctx: CanvasRenderingContext2D, texto: string, y: number) =>
    etiqueta(ctx, texto, ctx.measureText(texto).width / 2 + 14, y);

  // El mismo formato que el resto de la escala.
  const enCifras = (precio: number) =>
    grafico?.options().localization.priceFormatter?.(precio as never) ?? serie.priceFormatter().format(precio);

  const velas = () => serie.data() as readonly Vela[];

  function linea(ctx: CanvasRenderingContext2D, x1: number, y1: number, x2: number, y2: number) {
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.lineTo(x2, y2);
    ctx.stroke();
  }

  function pintarUno(ctx: CanvasRenderingContext2D, d: Pintado, anchura: number, parte: number) {
    if (!grafico) return;
    const y = serie.priceToCoordinate(d.precio);
    const y2 = d.precio2 === undefined ? null : serie.priceToCoordinate(d.precio2);
    const horas = velas().map((v) => v.time);
    const x = xDeHora(grafico, horas, d.hora);
    const intensidad = d.antiguo ? ATENUADO : 1;
    mudo = d.antiguo;
    ctx.globalAlpha = intensidad;
    ctx.strokeStyle = color("acento");
    ctx.fillStyle = color("acento");
    ctx.lineWidth = 2;
    if (y === null) return;

    if (d.tipo === "flecha") {
      const vela = velas().find((v) => v.time === d.hora);
      const abajo = d.lado === "abajo";
      const pie = vela ? serie.priceToCoordinate(abajo ? vela.low : vela.high) : y;
      if (x === null || pie === null) return;
      const sentido = abajo ? 1 : -1;
      const punta = pie + sentido * (6 + 8 * (1 - parte)); // Llega desde fuera hasta la vela.
      ctx.globalAlpha = parte * intensidad;
      ctx.beginPath();
      ctx.moveTo(x, punta);
      ctx.lineTo(x - 6, punta + sentido * 9);
      ctx.lineTo(x + 6, punta + sentido * 9);
      ctx.fill();
      etiqueta(ctx, d.etiqueta, x, punta + sentido * 20);
    } else if (d.tipo === "linea") {
      ctx.setLineDash([3, 5]);
      linea(ctx, 0, y, anchura * parte, y);
      ctx.setLineDash([]);
      ctx.globalAlpha = parte * intensidad;
      rotulo(ctx, d.etiqueta, y);
    } else if (d.tipo === "zona" && y2 !== null) {
      ctx.globalAlpha = 0.22 * intensidad;
      ctx.fillRect(0, Math.min(y, y2), anchura * parte, Math.abs(y - y2));
      ctx.globalAlpha = intensidad;
      ctx.lineWidth = 1;
      for (const borde of [y, y2]) linea(ctx, 0, borde, anchura * parte, borde);
      ctx.globalAlpha = parte * intensidad;
      rotulo(ctx, d.etiqueta, (y + y2) / 2);
    } else if (d.tipo === "tendencia" && y2 !== null && d.hora2 !== undefined) {
      const x2 = xDeHora(grafico, horas, d.hora2);
      if (x === null || x2 === null || x2 === x) return;
      // En una temporalidad mucho mayor los dos puntos casi coinciden: sin prolongar, o saldría casi vertical.
      const fin = Math.abs(x2 - x) < 12 ? x2 : Math.max(anchura, x2);
      const hasta = x + (fin - x) * parte;
      linea(ctx, x, y, hasta, y + ((y2 - y) * (hasta - x)) / (x2 - x));
      for (const [px, py] of [[x, y], [x2, y2]]) {
        ctx.beginPath();
        ctx.arc(px, py, 4, 0, 2 * Math.PI);
        ctx.fill();
      }
      ctx.globalAlpha = parte * intensidad;
      etiqueta(ctx, d.etiqueta, x, y - 16);
    } else if (d.tipo === "velas" && y2 !== null && d.hora2 !== undefined) {
      const x2 = xDeHora(grafico, horas, d.hora2);
      if (x === null || x2 === null) return;
      const medio = grafico.timeScale().options().barSpacing / 2 + 2;
      const izquierda = Math.min(x, x2) - medio;
      const ancho = Math.abs(x2 - x) + 2 * medio;
      const arriba = Math.min(y, y2) - 4;
      const alto = Math.abs(y - y2) + 8;
      ctx.globalAlpha = 0.18 * parte * intensidad;
      ctx.fillRect(izquierda, arriba, ancho, alto);
      ctx.globalAlpha = parte * intensidad;
      ctx.strokeRect(izquierda, arriba, ancho, alto);
      etiqueta(ctx, d.etiqueta, izquierda + ancho / 2, arriba - 12);
    } else if (d.tipo === "barrida" && y2 !== null) {
      if (x === null) return;
      ctx.setLineDash([3, 4]);
      linea(ctx, x - 90 * parte, y, x + 12, y); // El nivel que la mecha pasó.
      ctx.setLineDash([]);
      ctx.globalAlpha = parte * intensidad;
      ctx.beginPath();
      ctx.arc(x, y2, 9, 0, 2 * Math.PI);
      ctx.stroke();
      etiqueta(ctx, d.etiqueta, x, y2 + (y2 > y ? 20 : -20));
    } else if (d.tipo === "rango" && y2 !== null) {
      const px = anchura * 0.6;
      const punta = y + (y2 - y) * parte;
      const sentido = y2 > y ? 1 : -1;
      linea(ctx, px - 40, y, px + 40, y);
      linea(ctx, px, y, px, punta);
      linea(ctx, px - 40, y2, px + 40, y2);
      ctx.beginPath();
      ctx.moveTo(px, punta);
      ctx.lineTo(px - 5, punta - sentido * 8);
      ctx.lineTo(px + 5, punta - sentido * 8);
      ctx.fill();
      ctx.globalAlpha = parte * intensidad;
      etiqueta(ctx, `${d.etiqueta}: ${enCifras(Math.abs(d.precio2! - d.precio))}`, px, (y + y2) / 2);
    } else if (d.tipo === "riesgo" && y2 !== null) {
      const izquierda = anchura * 0.62;
      const ancho = (anchura - izquierda) * parte;
      const caja = (borde: number, tono: string, nombre: string) => {
        ctx.fillStyle = color(tono);
        ctx.globalAlpha = 0.22 * intensidad;
        ctx.fillRect(izquierda, Math.min(y, borde), ancho, Math.abs(y - borde));
        ctx.globalAlpha = parte * intensidad;
        ctx.fillStyle = color("texto");
        if (!mudo) ctx.fillText(nombre, izquierda + ancho / 2, (y + borde) / 2);
      };
      caja(y2, "baja", "Riesgo");
      const objetivo = d.precio3 === undefined ? null : serie.priceToCoordinate(d.precio3);
      if (objetivo !== null) caja(objetivo, "sube", "Beneficio");
      ctx.globalAlpha = parte * intensidad;
      etiqueta(ctx, d.etiqueta, izquierda + ancho / 2, y);
    } else if (d.tipo === "texto") {
      ctx.globalAlpha = parte * intensidad;
      rotulo(ctx, d.etiqueta, y);
    }
  }

  const primitiva: ISeriesPrimitive<Time> = {
    attached(puesto) {
      grafico = puesto.chart;
      repintar = puesto.requestUpdate;
    },
    detached() {
      cancelAnimationFrame(cuadro);
      clearTimeout(apagado);
    },
    paneViews: () => [
      {
        renderer: () => ({
          draw: (lienzo) =>
            lienzo.useMediaCoordinateSpace(({ context, mediaSize }) => {
              context.save();
              context.font = FUENTE;
              context.textAlign = "center";
              context.textBaseline = "middle";
              const ahora = performance.now();
              for (const d of dibujos) pintarUno(context, d, mediaSize.width, avance(ahora, d.inicio, TRAZO_MS));
              const y = destacado === undefined ? null : serie.priceToCoordinate(destacado);
              if (y !== null) {
                context.globalAlpha = 1;
                context.strokeStyle = color("texto");
                context.lineWidth = 3;
                linea(context, 0, y, mediaSize.width, y);
              }
              context.restore();
            }),
        }),
      },
    ],
    priceAxisViews: () => eje,
    // Que lo que explica el paso quepa en la escala de precios.
    autoscaleInfo: () => {
      const precios = [...dibujos.filter((d) => !d.antiguo).flatMap(preciosDe), ...(destacado === undefined ? [] : [destacado])];
      return precios.length ? { priceRange: { minValue: Math.min(...precios), maxValue: Math.max(...precios) } } : null;
    },
  };
  serie.attachPrimitive(primitiva);

  function animar() {
    repintar();
    if (dibujos.some((d) => avance(performance.now(), d.inicio, TRAZO_MS) < 1)) cuadro = requestAnimationFrame(animar);
  }

  const vista = (precio: number, fondo: string, texto: string): ISeriesPrimitiveAxisView => ({
    coordinate: () => serie.priceToCoordinate(precio) ?? -100,
    text: () => enCifras(precio),
    textColor: () => color(texto),
    backColor: () => color(fondo),
  });

  function ponerEje() {
    const actuales = dibujos.filter((d) => !d.antiguo && d.tipo !== "flecha");
    const precios = [...new Set(actuales.flatMap((d) => (CON_SEGUNDO.includes(d.tipo) && d.tipo !== "tendencia" ? preciosDe(d) : [d.precio])))];
    eje = precios.map((p) => vista(p, "acento", "sobre-acento"));
    if (destacado !== undefined) eje.push(vista(destacado, "texto", "fondo"));
  }

  // Lleva a la vista las horas de lo que se explica; sin ellas, vuelve donde estaba.
  function desplazar() {
    const escala = grafico?.timeScale();
    const visible = escala?.getVisibleLogicalRange();
    if (!escala || !visible || velas().length < 2) return;
    const horas = velas().map((v) => v.time);
    const indices = dibujos
      .filter((d) => !d.antiguo && CON_HORA.includes(d.tipo))
      .flatMap((d) => [d.hora, d.hora2 ?? d.hora])
      // Lo anterior a las velas cargadas no se puede enseñar: se llega hasta la primera.
      .map((h) => Math.min(horas.length - 1, Math.max(0, indiceDeHora(horas, h))));
    const desde = base ?? visible;
    const [min, max] = [Math.min(...indices), Math.max(...indices)];
    if (indices.length === 0 || (min >= desde.from && max <= desde.to)) {
      if (base) escala.setVisibleLogicalRange(base);
      base = undefined;
      return;
    }
    base = desde;
    const ancho = Math.max(desde.to - desde.from, max - min + 20);
    const centro = (min + max) / 2;
    escala.setVisibleLogicalRange({ from: (centro - ancho / 2) as Logical, to: (centro + ancho / 2) as Logical });
  }

  return {
    /** `delPaso`: cuántos dibujos del final son del paso que se enseña. */
    pintar(nuevos: DibujoChat[], vuelta: number, delPaso: number) {
      cancelAnimationFrame(cuadro);
      // En cada vuelta se trazan los del paso; los de los anteriores ya están puestos, atenuados.
      const otraVuelta = vuelta !== vueltaPintada;
      const antes = new Map(dibujos.map((d) => [clave(d), d.inicio]));
      vueltaPintada = vuelta;
      const quieto = matchMedia("(prefers-reduced-motion: reduce)").matches;
      const ahora = performance.now();
      dibujos = nuevos.map((d, i) => {
        const antiguo = i < nuevos.length - delPaso;
        const inicio = otraVuelta ? (!quieto && !antiguo ? ahora : -TRAZO_MS) : (antes.get(clave(d)) ?? -TRAZO_MS);
        return { ...d, antiguo, inicio }; // Al deshacer vuelven como estaban.
      });
      destacado = undefined;
      ponerEje();
      desplazar();
      animar();
    },
    /** Con otras velas, la vista guardada ya no sirve: se vuelve a llevar el paso a la vista. */
    otrasVelas() {
      base = undefined;
      cancelAnimationFrame(espera);
      // La librería recoloca la vista en el siguiente fotograma: antes se leería la de las velas anteriores.
      espera = requestAnimationFrame(() => (espera = requestAnimationFrame(desplazar)));
    },
    /** Marca un momento el precio pulsado en el texto. */
    destacar(precio: number) {
      clearTimeout(apagado);
      destacado = precio;
      ponerEje();
      repintar();
      apagado = setTimeout(() => {
        destacado = undefined;
        ponerEje();
        repintar();
      }, DESTACADO_MS);
    },
    quitar() {
      cancelAnimationFrame(cuadro);
      cancelAnimationFrame(espera);
      clearTimeout(apagado);
      serie.detachPrimitive(primitiva);
    },
  };
}
