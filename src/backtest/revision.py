"""Revisión a ciegas: Miguel marca la tendencia de momentos al azar de un activo, sin ver el futuro."""

import csv
import json
import random
import re
from html import escape
from pathlib import Path

from src.backtest import calibracion, graficos
from src.backtest.informe import cargar_mercados, es_venta, guardar_csv
from src.estrategia.estructura import invertir
from src.estrategia.medidas import medir
from src.estrategia.senales import Mercado
from src.velas import Vela, agrupar

# Temporalidad, velas que se muestran: de la visión amplia a la entrada.
VISTAS = ((3600, 120), (900, 120), (300, 120), (60, 120))
ACTIVO = "BOOM500"
HISTORIA_MINIMA = 5 * 1440  # Minutos previos: 120 velas de 1H.
SEPARACION = 1440  # Minutos mínimos entre dos casos, para que no se parezcan.
# Temporalidades en las que se marca tendencia y fuerza.
ETIQUETADAS = {3600: "1H", 900: "15m", 300: "5m", 60: "1m"}
CAMPOS = [f"{tf}_{c}" for tf in calibracion.TEMPORALIDADES for c in ("dir", "fuerza")]
DESCRIPCIONES = [f"{tf}_desc" for tf in calibracion.TEMPORALIDADES]
COLUMNAS = [c for tf in calibracion.TEMPORALIDADES for c in (f"{tf}_dir", f"{tf}_fuerza", f"{tf}_desc")]

GUION = """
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
  bajar("respuestas.csv", "text/csv", filas.join("\\n"));
});
const propio = decodeURIComponent(location.pathname.split("/").pop()) || "revision.html";
let archivo = null;  // El elegido en la ventana de guardar; después se reutiliza sin preguntar.
document.getElementById("copia").addEventListener("click", async () => {
  const copia = Date.now();
  // Sin escapar "<", una descripción podría cerrar la etiqueta que guarda las respuestas.
  incrustado.textContent =
    JSON.stringify({ copia: copia, datos: datos }).replace(/</g, "\\\\u003c");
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
"""

ESTILO_EXTRA = """
[hidden] { display:none !important; }
body { max-width:1280px; padding:8px 16px 0; }
h1 { font-size:18px; margin:0; } h2 { font-size:15px; margin:0 12px 0 0; }
header { display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 20px; }
details { color:var(--suave); } details[open] { width:100%; } summary { cursor:pointer; }
button, textarea { font:inherit; color:var(--texto); background:var(--fondo);
  border:1px solid var(--rejilla); border-radius:6px; }
button { padding:4px 12px; cursor:pointer; } button:disabled { opacity:.4; cursor:default; }
nav { display:flex; flex-wrap:wrap; align-items:center; gap:6px; margin:8px 0; }
#numeros { display:flex; flex-wrap:wrap; gap:3px; width:100%; }
#numeros button { width:28px; padding:1px 0; font-size:12px; }
#numeros .hecho { background:var(--sube); border-color:var(--sube); color:#fff; }
#numeros [aria-current="true"] { outline:2px solid var(--entrada); outline-offset:1px; }
.pestanas { display:flex; align-items:center; gap:4px; border-bottom:1px solid var(--rejilla); }
[role="tab"] { border:0; border-bottom:3px solid transparent; border-radius:0; padding:6px 14px; }
[role="tab"]::after { content:" ✓"; color:var(--sube); visibility:hidden; }
[role="tab"].hecha::after { visibility:visible; }
[role="tab"][aria-selected="true"] { border-bottom-color:var(--entrada); }
[role="tabpanel"] { display:grid; grid-template-columns:minmax(0,1fr) 310px; gap:16px; padding-top:10px; }
.grafico svg { max-height:max(260px, calc(100dvh - 240px)); }
.marcas { display:flex; flex-direction:column; gap:10px; }
fieldset { border:0; margin:0; padding:0; display:flex; flex-wrap:wrap; gap:6px; }
legend { padding:0; margin-bottom:4px; color:var(--suave); }
.opcion { border:1px solid var(--rejilla); border-radius:6px; padding:4px 8px; cursor:pointer; }
.opcion:has(:checked) { border-color:var(--entrada); box-shadow:inset 0 0 0 1px var(--entrada); }
.borrar { align-self:flex-start; font-size:12px; }
textarea { width:100%; box-sizing:border-box; padding:6px; flex:1; min-height:90px; resize:vertical; }
footer { position:sticky; bottom:0; background:var(--fondo); padding:8px 0; margin-top:8px;
  border-top:1px solid var(--rejilla); display:flex; flex-wrap:wrap; align-items:center; gap:8px; }
@media (max-width:800px) { [role="tabpanel"] { grid-template-columns:minmax(0,1fr); } }
"""


def elegir_momentos(mercado: Mercado, cantidad: int, semilla: int) -> list[int]:
    """Posiciones de vela de 1m al azar, separadas entre sí y en orden mezclado."""
    azar = random.Random(semilla)
    tramo = len(mercado.minutos) - 1 - HISTORIA_MINIMA
    if tramo < 0:
        return []
    cantidad = min(cantidad, tramo // SEPARACION + 1)
    # Se reparte al azar lo que sobra tras reservar la separación: así siempre caben todos.
    sobrante = tramo - (cantidad - 1) * SEPARACION
    huecos = sorted(azar.randint(0, sobrante) for _ in range(cantidad))
    elegidos = [HISTORIA_MINIMA + h + n * SEPARACION for n, h in enumerate(huecos)]
    # Sin orden de fecha: dos casos seguidos no deben ser días seguidos.
    azar.shuffle(elegidos)
    return elegidos


def velas_visibles(mercado: Mercado, simbolo: str, indice: int) -> dict[int, list[Vela]]:
    """Lo que se sabía antes de la vela de 1m en la posición `indice`, a precios reales."""
    visto = mercado.minutos[:indice]
    reales = invertir(visto) if es_venta(simbolo) else visto
    # base=granularidad conserva la vela que todavía se está formando.
    return {
        granularidad: agrupar(reales, granularidad, base=granularidad)[-cantidad:]
        for granularidad, cantidad in VISTAS
    }


def casillas(tf: str, numero: int) -> str:
    """Tendencia, fuerza y descripción de una temporalidad."""

    def opciones(campo: str, titulo: str, valores: list[tuple[str, str]]) -> str:
        botones = "".join(
            f'<label class="opcion"><input type="radio" name="c{numero}-{tf}_{campo}" '
            f'value="{valor}" data-campo="{tf}_{campo}"> {nombre}</label>'
            for valor, nombre in valores
        )
        return f"<fieldset><legend>{titulo}</legend>{botones}</fieldset>"

    return (
        '<div class="marcas">'
        + opciones("dir", f"Tendencia {tf}", [(d, d) for d in ("alcista", "bajista", "lateral")])
        + opciones("fuerza", "Fuerza", [("1", "1 débil"), ("2", "2 media"), ("3", "3 fuerte")])
        + '<button type="button" class="borrar">Borrar marcas</button>'
        + f'<textarea rows="5" data-campo="{tf}_desc" aria-label="Descripción de {tf}" '
        f'placeholder="Describe lo que ves en {tf} (opcional)"></textarea></div>'
    )


def graficos_hasta_entrar(mercado: Mercado, simbolo: str, indice: int, numero: int = 1) -> str:
    """Una pestaña por temporalidad, con su gráfico y sus casillas."""
    pestanas, paneles = [], []
    for orden, (granularidad, velas) in enumerate(velas_visibles(mercado, simbolo, indice).items()):
        tf = ETIQUETADAS[granularidad]
        marca = f"p{numero}-{tf}"
        pestanas.append(
            f'<button type="button" role="tab" id="{marca}" data-tf="{tf}" '
            f'aria-selected="{"false" if orden else "true"}">{tf}</button>'
        )
        dibujo = graficos.dibujar(velas, granularidad, [], [], [], alto=500, margen_derecho=8)
        paneles.append(
            f'<div role="tabpanel" aria-labelledby="{marca}"{" hidden" if orden else ""}>'
            f'<div class="grafico">{dibujo}</div>{casillas(tf, numero)}</div>'
        )
    return (
        f'<div class="pestanas" role="tablist" aria-label="Temporalidad del caso {numero}">'
        f"<h2>Caso {numero}</h2>{''.join(pestanas)}</div>{''.join(paneles)}"
    )


def medir_caso(mercado: Mercado, simbolo: str, indice: int) -> list[dict]:
    """Medidas de lo que se ve en el caso, para cada ventana posible. No salen en la página."""
    visibles = velas_visibles(mercado, simbolo, indice)
    filas = []
    for granularidad, tf in ETIQUETADAS.items():
        for n in calibracion.VENTANAS:
            medidas = medir(visibles[granularidad][-n:])
            filas.append(
                {
                    "id": identificador(simbolo, mercado, indice),
                    "tf": tf,
                    "n": n,
                    **{campo: round(valor, 4) for campo, valor in medidas._asdict().items()},
                }
            )
    return filas


def identificador(simbolo: str, mercado: Mercado, indice: int) -> str:
    return f"{simbolo}-{mercado.minutos[indice].epoch}"


def pagina(simbolo: str, mercado: Mercado, casos: list[int], semilla: int) -> str:
    secciones, numeros = [], []
    for numero, indice in enumerate(casos, 1):
        clave = escape(identificador(simbolo, mercado, indice))
        oculto = " hidden" if numero > 1 else ""
        secciones.append(
            f'<section data-id="{clave}"{oculto}>'
            f"{graficos_hasta_entrar(mercado, simbolo, indice, numero)}</section>"
        )
        numeros.append(f'<button type="button">{numero}</button>')
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Revisión a ciegas</title><style>{graficos.ESTILO}{ESTILO_EXTRA}</style></head>"
        f"<body><header><h1>Revisión a ciegas · {escape(simbolo)}</h1><span id=\"avance\"></span>"
        "<details><summary>Cómo se rellena</summary><p>Cada caso es un momento al azar: los gráficos "
        "se cortan ahí y no se ve qué pasó después. No busques esas fechas en MT5 ni en Deriv.</p>"
        "<p>En cada pestaña marca la <b>tendencia del precio</b> (alcista = sube) y su <b>fuerza</b> "
        "de 1 a 3, mirando el tramo que tú mirarías, y describe con tus palabras el escenario que "
        "ves.</p><p>Las respuestas se van guardando solo en este navegador, no dentro de este "
        "archivo. Para meterlas en el archivo (y poder pasarlo), pulsa <b>Guardar en el archivo</b> "
        "y, la primera vez, elige este mismo archivo y acepta reemplazarlo. Al terminar, pulsa "
        "<b>Descargar respuestas</b>.</p></details></header>"
        '<nav aria-label="Casos"><button type="button" id="anterior">← Anterior</button>'
        '<button type="button" id="siguiente">Siguiente →</button>'
        f'<div id="numeros">{"".join(numeros)}</div></nav>'
        f"<main>{''.join(secciones)}</main>"
        '<footer><button type="button" id="copia">Guardar en el archivo</button>'
        '<button type="button" id="descargar">Descargar respuestas</button>'
        '<span id="aviso" role="status"></span></footer>'
        '<script type="application/json" id="guardado">{"copia": "", "datos": {}}</script>'
        f"<script>const SEMILLA = {json.dumps(semilla)}, TOTAL = {len(casos)}, "
        f"CAMPOS = {json.dumps(CAMPOS)}, COLUMNAS = {json.dumps(COLUMNAS)};"
        f"{GUION}</script></body></html>"
    )


def carpeta(raiz: Path) -> Path:
    return raiz / "datos" / "revision"


def leer_guardado(texto: str) -> tuple[str, dict]:
    """Bloque de respuestas incrustado en una página: su texto y su contenido."""
    hueco = re.search(r'id="guardado">(.*?)</script>', texto, re.DOTALL)
    bloque = hueco[1] if hueco else '{"copia": "", "datos": {}}'
    return bloque, json.loads(bloque)


def apartar_respuestas(pagina_anterior: Path) -> Path | None:
    """Si la página tiene respuestas dentro, la renombra para no sobrescribirlas."""
    if not pagina_anterior.exists():
        return None
    guardado = leer_guardado(pagina_anterior.read_text(encoding="utf-8"))[1]
    if not guardado["datos"]:
        return None
    destino = pagina_anterior.with_name(f"revision-respondida-{guardado['copia']}.html")
    return pagina_anterior.replace(destino)


def conservar_respuestas(anterior: str, nueva: str) -> str:
    """Pasa a la página nueva las respuestas de la anterior, solo si son de los mismos casos."""
    bloque, guardado = leer_guardado(anterior)
    casos = set(re.findall(r'<section data-id="([^"]+)"', nueva))
    if not guardado["datos"] or not set(guardado["datos"]) <= casos:
        return nueva
    return nueva.replace(leer_guardado(nueva)[0], bloque, 1)


def preparar(raiz: Path, config: dict, cantidad: int, semilla: int, simbolo: str = ACTIVO) -> None:
    mercados, _ = cargar_mercados(raiz, config)
    if simbolo not in mercados:
        raise SystemExit(f"No hay datos de {simbolo}. Ejecuta antes: python -m src descargar")
    mercado = mercados[simbolo]
    casos = elegir_momentos(mercado, cantidad, semilla)
    destino = carpeta(raiz)
    destino.mkdir(parents=True, exist_ok=True)
    nueva = pagina(simbolo, mercado, casos, semilla)
    if apartada := apartar_respuestas(destino / "revision.html"):
        nueva = conservar_respuestas(apartada.read_text(encoding="utf-8"), nueva)
        print(f"La página anterior tenía respuestas; se conserva en {apartada}")
    (destino / "revision.html").write_text(nueva, encoding="utf-8")
    guardar_csv(
        destino / "medidas.csv",
        [fila for indice in casos for fila in medir_caso(mercado, simbolo, indice)],
    )
    print(f"{len(casos)} casos de {simbolo}. Ábrelo en el navegador: {destino / 'revision.html'}")


def leer(archivo: Path) -> list[dict]:
    with archivo.open(newline="", encoding="utf-8-sig") as entrada:
        return list(csv.DictReader(entrada))


def corregir(raiz: Path, respuestas: Path) -> None:
    medidas = carpeta(raiz) / "medidas.csv"
    if not medidas.exists() or not respuestas.exists():
        raise SystemExit("Faltan las medidas (python -m src revisar) o el archivo de respuestas.")
    print("Tendencia: fórmulas ajustadas a lo que marcaste")
    print("\n".join(calibracion.informe(leer(respuestas), leer(medidas))))
