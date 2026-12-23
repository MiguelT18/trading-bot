// Pinta los dibujos del trader y los pone y mueve con el ratón o el dedo.
import type { IChartApi, ISeriesApi, ISeriesPrimitive, Time } from "lightweight-charts";

import type { Vela } from "@/lib/api";
import { color } from "@/lib/tema";
import {
  horaDeIndice,
  indiceDeHora,
  tocado,
  TIPOS_TRAZO,
  type EnPantalla,
  type Pixel,
  type Punto,
  type TipoTrazo,
  type Trazo,
} from "@/lib/trazos";

const MARGEN_RATON_PX = 8;
const MARGEN_DEDO_PX = 22; // 44 px de zona táctil.
const MOVIDO_PX = 6; // Menos es un toque; más, el usuario está desplazando el gráfico.

export type AvisosTrazos = {
  alPoner: (puntos: Punto[]) => void;
  alCambiar: (trazo: Trazo) => void;
  alElegir: (id: string | undefined) => void;
};

export function crearTrazos(api: IChartApi, serie: ISeriesApi<"Candlestick">, contenedor: HTMLElement) {
  let trazos: Trazo[] = [];
  let elegido: string | undefined;
  let herramienta: TipoTrazo | undefined;
  let puestos: Punto[] = []; // De la herramienta en curso.
  let cursor: Punto | undefined;
  let arrastre: { trazo: Trazo; asa: number | null; desde: Pixel; vivo: Trazo } | undefined;
  let pulsado: Pixel | undefined;
  let avisos: AvisosTrazos | undefined;
  let repintar = () => {};

  const horas = () => (serie.data() as readonly Vela[]).map((v) => v.time);

  // La librería solo sitúa posiciones enteras: entre dos velas se interpola.
  function x(hora: number, lista: number[]) {
    const indice = indiceDeHora(lista, hora);
    const suelo = Math.floor(indice);
    const izquierda = api.timeScale().logicalToCoordinate(suelo as never);
    const derecha = api.timeScale().logicalToCoordinate((suelo + 1) as never);
    return izquierda === null || derecha === null ? null : izquierda + (indice - suelo) * (derecha - izquierda);
  }

  function enPantalla(trazo: Trazo, lista: number[]): EnPantalla | undefined {
    const [a, b = a] = trazo.puntos.map((p) => {
      const px = x(p.hora, lista);
      const py = serie.priceToCoordinate(p.precio);
      return px === null || py === null ? undefined : { x: px, y: py };
    });
    return a && b ? { id: trazo.id, tipo: trazo.tipo, a, b } : undefined;
  }

  const visibles = () => {
    const lista = horas();
    return trazos
      .map((t) => (arrastre?.trazo.id === t.id ? arrastre.vivo : t))
      .map((t) => enPantalla(t, lista))
      .filter((d) => d !== undefined);
  };

  function pintarUno(ctx: CanvasRenderingContext2D, d: EnPantalla, anchura: number, destacado: boolean) {
    ctx.strokeStyle = color("texto");
    ctx.fillStyle = color("texto");
    ctx.lineWidth = destacado ? 2.5 : 1.5;
    if (d.tipo === "zona") {
      const arriba = Math.min(d.a.y, d.b.y);
      ctx.globalAlpha = destacado ? 0.2 : 0.1;
      ctx.fillRect(0, arriba, anchura, Math.abs(d.a.y - d.b.y));
      ctx.globalAlpha = 0.8;
    }
    ctx.beginPath();
    if (d.tipo === "tendencia") {
      ctx.moveTo(d.a.x, d.a.y);
      const dx = d.b.x - d.a.x;
      ctx.lineTo(d.b.x, d.b.y);
      if (dx > 0 && d.b.x < anchura) ctx.lineTo(anchura, d.b.y + ((anchura - d.b.x) * (d.b.y - d.a.y)) / dx);
    } else {
      for (const y of d.tipo === "zona" ? [d.a.y, d.b.y] : [d.a.y]) {
        ctx.moveTo(0, y);
        ctx.lineTo(anchura, y);
      }
    }
    ctx.stroke();
    ctx.globalAlpha = 1;
    if (!destacado) return;
    const asas =
      d.tipo === "tendencia" ? [d.a, d.b] : d.tipo === "zona" ? [d.a.y, d.b.y].map((y) => ({ x: anchura / 2, y })) : [{ x: anchura / 2, y: d.a.y }];
    for (const asa of asas) {
      ctx.fillStyle = color("fondo-grafico");
      ctx.beginPath();
      ctx.arc(asa.x, asa.y, 6, 0, 2 * Math.PI);
      ctx.fill();
      ctx.stroke();
    }
  }

  const primitiva: ISeriesPrimitive<Time> = {
    attached: (puesta) => {
      repintar = puesta.requestUpdate;
    },
    paneViews: () => [
      {
        renderer: () => ({
          draw: (lienzo) =>
            lienzo.useMediaCoordinateSpace(({ context, mediaSize }) => {
              context.save();
              for (const d of visibles()) pintarUno(context, d, mediaSize.width, d.id === elegido);
              // Lo que se está poniendo, hasta donde va el puntero.
              if (herramienta && puestos.length > 0 && cursor) {
                const boceto = enPantalla({ id: "", tipo: herramienta, puntos: [puestos[0], cursor] }, horas());
                if (boceto) pintarUno(context, boceto, mediaSize.width, true);
              }
              context.restore();
            }),
        }),
      },
    ],
  };
  serie.attachPrimitive(primitiva);

  const donde = (e: PointerEvent): Pixel => {
    const caja = contenedor.getBoundingClientRect();
    return { x: e.clientX - caja.left, y: e.clientY - caja.top };
  };
  function punto({ x: px, y }: Pixel): Punto | undefined {
    const indice = api.timeScale().coordinateToLogical(px);
    const precio = serie.coordinateToPrice(y);
    return indice === null || precio === null || precio <= 0 ? undefined : { hora: horaDeIndice(horas(), indice), precio };
  }
  const margen = (e: PointerEvent) => (e.pointerType === "mouse" ? MARGEN_RATON_PX : MARGEN_DEDO_PX);

  function movido(vivo: Trazo, asa: number | null, desde: Pixel, hasta: Pixel): Trazo {
    const lista = horas();
    const puntos = vivo.puntos.map((original, i) => {
      if (asa !== null && asa !== i) return original;
      const px = x(original.hora, lista);
      const py = serie.priceToCoordinate(original.precio);
      if (px === null || py === null) return original;
      // La horizontal y la zona solo se mueven en precio.
      const nuevo = punto({ x: vivo.tipo === "tendencia" ? px + hasta.x - desde.x : px, y: py + hasta.y - desde.y });
      return nuevo ? { hora: vivo.tipo === "tendencia" ? nuevo.hora : original.hora, precio: nuevo.precio } : original;
    });
    return { ...vivo, puntos };
  }

  const pulsar = (e: PointerEvent) => {
    pulsado = undefined;
    if (e.defaultPrevented || e.button > 0) return; // Ya se ha cogido una línea de la operación.
    const p = donde(e);
    pulsado = p;
    if (herramienta) return; // Arrastrando se desplaza el gráfico; el punto se pone al soltar sin moverse.
    const encima = tocado(p, visibles(), margen(e));
    const trazo = encima && trazos.find((t) => t.id === encima.id);
    if (!trazo) return;
    e.preventDefault();
    contenedor.setPointerCapture(e.pointerId);
    api.applyOptions({ handleScroll: false, handleScale: false });
    arrastre = { trazo, asa: encima.asa, desde: p, vivo: trazo };
    avisos?.alElegir(trazo.id);
  };
  const mover = (e: PointerEvent) => {
    const p = donde(e);
    if (arrastre) {
      if (Math.hypot(p.x - arrastre.desde.x, p.y - arrastre.desde.y) < MOVIDO_PX && arrastre.vivo === arrastre.trazo) return;
      arrastre.vivo = movido(arrastre.trazo, arrastre.asa, arrastre.desde, p);
      repintar();
    } else if (herramienta) {
      cursor = punto(p);
      contenedor.style.cursor = "crosshair";
      if (puestos.length > 0) repintar();
    } else if (!e.defaultPrevented && e.pointerType === "mouse" && tocado(p, visibles(), MARGEN_RATON_PX)) {
      contenedor.style.cursor = "move";
    }
  };
  const soltar = (e: PointerEvent) => {
    const inicio = pulsado;
    pulsado = undefined;
    if (arrastre) {
      const { trazo, vivo } = arrastre;
      arrastre = undefined;
      api.applyOptions({ handleScroll: true, handleScale: true });
      if (vivo !== trazo && e.type === "pointerup") avisos?.alCambiar(vivo);
      repintar();
      return;
    }
    const p = donde(e);
    if (!inicio || e.type !== "pointerup" || Math.hypot(p.x - inicio.x, p.y - inicio.y) >= MOVIDO_PX) return;
    if (!herramienta) return avisos?.alElegir(undefined);
    const nuevo = punto(p);
    if (!nuevo) return;
    puestos = [...puestos, nuevo];
    if (puestos.length === TIPOS_TRAZO[herramienta].puntos) {
      const hechos = puestos;
      puestos = [];
      avisos?.alPoner(hechos);
    }
    repintar();
  };

  contenedor.addEventListener("pointerdown", pulsar, { capture: true });
  contenedor.addEventListener("pointermove", mover);
  contenedor.addEventListener("pointerup", soltar);
  contenedor.addEventListener("pointercancel", soltar);

  return {
    pintar(nuevos: Trazo[], nuevoElegido: string | undefined, nuevaHerramienta: TipoTrazo | undefined, nuevosAvisos: AvisosTrazos) {
      if (nuevaHerramienta !== herramienta) {
        puestos = [];
        cursor = undefined;
        contenedor.style.cursor = "";
      }
      [trazos, elegido, herramienta, avisos] = [nuevos, nuevoElegido, nuevaHerramienta, nuevosAvisos];
      repintar();
    },
    quitar() {
      contenedor.removeEventListener("pointerdown", pulsar, { capture: true });
      contenedor.removeEventListener("pointermove", mover);
      contenedor.removeEventListener("pointerup", soltar);
      contenedor.removeEventListener("pointercancel", soltar);
    },
  };
}
