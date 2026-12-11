const incrustado = document.getElementById("guardado");
const guardado = JSON.parse(incrustado.textContent);
// Cada copia guardada usa su propio hueco: no se mezcla con lo que ya tenga este navegador.
const hueco = copia => "revision-v3-" + SEMILLA + (copia ? "-" + copia : "");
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
const temporalidades = CAMPOS.filter(c => c.endsWith("_dir")).map(c => c.slice(0, -4));
let actual = 0;
// En una tendencia lateral la fuerza no hace falta.
const marcada = (d, tf) => d[tf + "_dir"] === "lateral" || Boolean(d[tf + "_dir"] && d[tf + "_fuerza"]);
const completo = caso => temporalidades.every(tf => marcada(datos[caso.dataset.id] || {}, tf));
function guardar() {
  try { localStorage.setItem(clave, JSON.stringify(datos)); } catch (e) {}
  const valores = Object.values(datos);
  const tendencias = valores.reduce((n, d) => n + CAMPOS.filter(c => c.endsWith("dir") && d[c]).length, 0);
  document.getElementById("avance").textContent =
    tendencias + " de " + TOTAL * CAMPOS.length / 2 + " tendencias marcadas";
  casos.forEach((caso, i) => {
    numeros[i].classList.toggle("hecho", completo(caso));
    numeros[i].title = "Caso " + (i + 1) + (completo(caso) ? " (completo)" : "");
    caso.querySelectorAll("[role=tab]").forEach(pestana => {
      pestana.classList.toggle("hecha", marcada(datos[caso.dataset.id] || {}, pestana.dataset.tf));
    });
  });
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
numeros.forEach((boton, i) => boton.addEventListener("click", () => ver(i)));
document.getElementById("anterior").addEventListener("click", () => ver(actual - 1));
document.getElementById("siguiente").addEventListener("click", () => ver(actual + 1));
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
