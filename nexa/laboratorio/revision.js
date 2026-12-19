const incrustado = document.getElementById("guardado");
const guardado = JSON.parse(incrustado.textContent);
// Cada copia guardada usa su propio hueco: no se mezcla con lo que ya tenga este navegador.
// El tramo separa también las páginas de casos distintos generadas con la misma semilla.
const hueco = copia =>
  "revision-v3-" + (TRAMO ? TRAMO + "-" : "") + SEMILLA + (copia ? "-" + copia : "");
let clave = hueco(guardado.copia);
let datos = guardado.datos;
try { datos = JSON.parse(localStorage.getItem(clave)) || datos; } catch (e) {}
function bajar(nombre, tipo, texto) {
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(new Blob([texto], { type: tipo }));
  enlace.download = nombre;
  enlace.click();
}
const casos = [...document.querySelectorAll("section")];
const numeros = [...document.querySelectorAll("#numeros button")];
const segmentos = [...document.querySelectorAll("#segmentos span")];
const rejilla = document.getElementById("casos");
const temporalidades = CAMPOS.filter(c => c.endsWith("_dir")).map(c => c.slice(0, -4));
const FLECHAS = { alcista: "↑", bajista: "↓", lateral: "→" };
let actual = 0;
const respuestas = caso => datos[caso.dataset.id] || {};
// Lo que queda por responder en una temporalidad. En lateral la fuerza no hace falta.
function faltan(d, tf) {
  const pendiente = [];
  if (!d[tf + "_dir"]) pendiente.push("tendencia");
  if (!d[tf + "_fuerza"] && d[tf + "_dir"] !== "lateral") pendiente.push("fuerza");
  if (!(d[tf + "_desc"] || "").trim()) pendiente.push("descripción");
  return pendiente;
}
const marcada = (d, tf) => faltan(d, tf).length === 0;
const completo = caso => temporalidades.every(tf => marcada(respuestas(caso), tf));
const empezado = caso => Object.values(respuestas(caso)).some(Boolean);
function resumen(d, tf) {
  const dir = d[tf + "_dir"], fuerza = d[tf + "_fuerza"];
  if (!dir) return "Sin marcar";
  return FLECHAS[dir] + " " + dir + (fuerza && dir !== "lateral" ? " · fuerza " + fuerza : "");
}
function pintar() {
  casos.forEach((caso, i) => {
    const d = respuestas(caso), hecho = completo(caso);
    const estado = hecho ? " (completo)" : "";
    [numeros[i], segmentos[i]].forEach(marca => {
      marca.classList.toggle("hecho", hecho);
      marca.classList.toggle("empezado", !hecho && empezado(caso));
    });
    numeros[i].title = "Caso " + (i + 1) + estado;
    const puntos = numeros[i].querySelectorAll("i");
    caso.querySelectorAll("[role=tab]").forEach((pestana, n) => {
      const tf = pestana.dataset.tf, pendiente = faltan(d, tf);
      pestana.classList.toggle("hecha", marcada(d, tf));
      puntos[n].classList.toggle("hecha", marcada(d, tf));
      pestana.querySelector(".marcado").textContent = resumen(d, tf);
      pestana.querySelector(".falta").textContent =
        pendiente.length ? "Falta: " + pendiente.join(", ").replace(/, ([^,]*)$/, " y $1") : "✓ Completa";
    });
  });
  segmentos.forEach((marca, i) => marca.classList.toggle("actual", i === actual));
  const hecho = completo(casos[actual]);
  document.querySelector(".pildora").classList.toggle("completo", hecho);
  document.getElementById("actual").textContent =
    (hecho ? "✓ " : "") + "Caso " + (actual + 1) + " de " + TOTAL;
  document.getElementById("avance").textContent =
    casos.filter(completo).length + " de " + TOTAL + " casos completos";
}
function guardar() {
  try { localStorage.setItem(clave, JSON.stringify(datos)); } catch (e) {}
  pintar();
}
function elegir(caso, elegida) {
  const paneles = caso.querySelectorAll("[role=tabpanel]");
  caso.querySelectorAll("[role=tab]").forEach((pestana, i) => {
    pestana.setAttribute("aria-selected", i === elegida);
    pestana.tabIndex = i === elegida ? 0 : -1;
    paneles[i].hidden = i !== elegida;
  });
}
function ver(n) {
  actual = Math.min(Math.max(n, 0), casos.length - 1);
  casos.forEach((caso, i) => { caso.hidden = i !== actual; });
  numeros.forEach((boton, i) => boton.setAttribute("aria-current", i === actual));
  document.getElementById("anterior").disabled = actual === 0;
  document.getElementById("siguiente").disabled = actual === casos.length - 1;
  elegir(casos[actual], 0);
  pintar();
}
casos.forEach(caso => {
  const id = caso.dataset.id;
  const campos = caso.querySelectorAll("[data-campo]");
  campos.forEach(c => {
    const valor = (datos[id] || {})[c.dataset.campo] || "";
    if (c.type === "radio") c.checked = c.value === valor;
    else c.value = valor;
  });
  const anotar = () => {
    datos[id] = {};
    campos.forEach(c => {
      const campo = c.dataset.campo;
      if (c.type !== "radio") datos[id][campo] = c.value;
      else datos[id][campo] = c.checked ? c.value : datos[id][campo] || "";
    });
    guardar();
  };
  caso.addEventListener("input", anotar);
  const pestanas = [...caso.querySelectorAll("[role=tab]")];
  pestanas.forEach((pestana, i) => {
    pestana.addEventListener("click", () => elegir(caso, i));
    pestana.addEventListener("keydown", e => {
      const destino = { ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: pestanas.length - 1 }[e.key];
      if (destino === undefined) return;
      e.preventDefault();
      const nueva = (destino + pestanas.length) % pestanas.length;
      elegir(caso, nueva);
      pestanas[nueva].focus();
    });
  });
  caso.querySelectorAll(".borrar").forEach(boton => boton.addEventListener("click", () => {
    boton.closest("[role=tabpanel]").querySelectorAll("[type=radio]").forEach(c => { c.checked = false; });
    anotar();
  }));
});
numeros.forEach((boton, i) => boton.addEventListener("click", () => {
  ver(i);
  rejilla.hidePopover();
}));
document.getElementById("anterior").addEventListener("click", () => ver(actual - 1));
document.getElementById("siguiente").addEventListener("click", () => ver(actual + 1));
// Atajos: A, B, L marcan la tendencia; 1, 2, 3 la fuerza; las flechas cambian de caso.
const ATAJOS = { a: ["dir", "alcista"], b: ["dir", "bajista"], l: ["dir", "lateral"],
  1: ["fuerza", "1"], 2: ["fuerza", "2"], 3: ["fuerza", "3"] };
document.addEventListener("keydown", e => {
  if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
  if (document.querySelector(":popover-open")) return;
  if (e.target.matches("textarea")) {
    if (e.key === "Escape") e.target.blur();
    return;
  }
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") {
    // Con el foco puesto por teclado en una opción, las flechas se mueven entre opciones.
    if (e.target.matches("[type=radio]")) return;
    e.preventDefault();
    ver(actual + (e.key === "ArrowLeft" ? -1 : 1));
    return;
  }
  const atajo = ATAJOS[e.key.toLowerCase()];
  if (!atajo || e.repeat) return;
  const panel = casos[actual].querySelector("[role=tabpanel]:not([hidden])");
  panel.querySelector(`[data-campo$="_${atajo[0]}"][value="${atajo[1]}"]`).click();
});
// Tras un clic con el ratón se suelta el foco, para que las flechas sigan cambiando de caso.
document.addEventListener("pointerup", e => {
  if (e.target.closest("button:not([popovertarget]), .opcion")) {
    setTimeout(() => document.activeElement.blur());
  }
});
document.getElementById("descargar").addEventListener("click", () => {
  const comillas = t => '"' + String(t).replace(/"/g, '""') + '"';
  const filas = [["id", ...COLUMNAS].join(",")];
  for (const [id, d] of Object.entries(datos)) {
    filas.push([id, ...COLUMNAS.map(c => d[c] || "")].map(comillas).join(","));
  }
  bajar("respuestas.csv", "text/csv", filas.join("\n"));
});
const propio = decodeURIComponent(location.pathname.split("/").pop()) || "revision.html";
let archivo = null;  // El elegido en la ventana de guardar; después se reutiliza sin preguntar.
document.getElementById("copia").addEventListener("click", async () => {
  const copia = Date.now();
  // Sin escapar "<", una descripción podría cerrar la etiqueta que guarda las respuestas.
  incrustado.textContent =
    JSON.stringify({ copia: copia, datos: datos }).replace(/</g, "\\u003c");
  const texto = "<!doctype html>" + document.documentElement.outerHTML;
  // Sin ventana de guardar (Firefox, Safari) solo se puede descargar.
  if (!window.showSaveFilePicker) return bajar(propio, "text/html", texto);
  const aviso = document.getElementById("aviso");
  try {
    archivo = archivo || await window.showSaveFilePicker({
      suggestedName: propio, types: [{ accept: { "text/html": [".html"] } }] });
    const flujo = await archivo.createWritable();
    await flujo.write(texto);
    await flujo.close();
  } catch (e) {
    archivo = null;
    if (e.name !== "AbortError") aviso.textContent = "No se pudo guardar: " + e.message;
    return;
  }
  // Si se ha sobrescrito esta página, lo que se marque desde ahora va con la versión guardada.
  if (archivo.name === propio) { clave = hueco(copia); guardar(); }
  aviso.textContent = "Guardado en " + archivo.name;
});
guardar();
ver(Math.max(casos.findIndex(caso => !completo(caso)), 0));
