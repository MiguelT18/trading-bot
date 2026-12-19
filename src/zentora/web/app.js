"use strict";

const REFRESCO_MS = 5000;
const indice = document.querySelector("#indice");
const temporalidad = document.querySelector("#temporalidad");
const estado = document.querySelector("#estado");
const oscuro = matchMedia("(prefers-color-scheme: dark)");

let grafico;
let serie;
let turno = 0; // Descarta respuestas de una selección anterior.
let espera;
let cargada = false;

function colores() {
  const estilo = getComputedStyle(document.documentElement);
  const color = (nombre) => estilo.getPropertyValue(nombre).trim();
  return {
    layout: { background: { color: color("--fondo") }, textColor: color("--suave") },
    grid: { vertLines: { color: color("--linea") }, horzLines: { color: color("--linea") } },
  };
}

async function pedir(url) {
  const respuesta = await fetch(url);
  const datos = await respuesta.json();
  if (!respuesta.ok) throw new Error(datos.error);
  return datos;
}

async function actualizar() {
  clearTimeout(espera);
  const mio = ++turno;
  try {
    const consulta = new URLSearchParams({ indice: indice.value, temporalidad: temporalidad.value });
    const { velas } = await pedir(`/api/velas?${consulta}`);
    if (mio !== turno) return;
    if (cargada) {
      // Solo las nuevas: así no se pierde el zoom ni el desplazamiento del usuario.
      const ultima = serie.data().at(-1)?.time ?? 0;
      for (const vela of velas) if (vela.time >= ultima) serie.update(vela);
    } else {
      serie.setData(velas);
      cargada = true;
    }
    estado.textContent = `Actualizado a las ${new Date().toLocaleTimeString("es")}`;
  } catch (error) {
    if (mio !== turno) return;
    estado.textContent = `Sin datos: ${error.message} Reintentando…`;
  }
  espera = setTimeout(actualizar, REFRESCO_MS);
}

function cambiar() {
  cargada = false;
  serie.setData([]);
  estado.textContent = "Cargando…";
  localStorage.setItem("zentora", JSON.stringify([indice.value, temporalidad.value]));
  actualizar();
}

async function iniciar() {
  if (!window.LightweightCharts) {
    estado.textContent = "No se pudo cargar la librería del gráfico. Revisa tu conexión.";
    return;
  }
  const opciones = await pedir("/api/opciones");
  for (const nombre of opciones.indices) indice.add(new Option(nombre, nombre));
  for (const nombre of opciones.temporalidades) temporalidad.add(new Option(nombre, nombre));
  const [antes, marco] = JSON.parse(localStorage.getItem("zentora") ?? "[]");
  indice.value = opciones.indices.includes(antes) ? antes : "BOOM500";
  temporalidad.value = opciones.temporalidades.includes(marco) ? marco : "15m";

  const { createChart, CandlestickSeries } = window.LightweightCharts;
  grafico = createChart(document.querySelector("#grafico"), {
    autoSize: true,
    timeScale: { timeVisible: true, secondsVisible: false },
    ...colores(),
  });
  serie = grafico.addSeries(CandlestickSeries, { priceFormat: { precision: 3, minMove: 0.001 } });
  oscuro.addEventListener("change", () => grafico.applyOptions(colores()));
  indice.addEventListener("change", cambiar);
  temporalidad.addEventListener("change", cambiar);
  actualizar();
}

iniciar().catch((error) => {
  estado.textContent = `No se pudo iniciar: ${error.message}`;
});
