"""Revisión a ciegas: Miguel marca la tendencia de momentos al azar de un activo, sin ver el futuro."""

import csv
import json
import random
import re
from html import escape
from pathlib import Path

from src import velas as historico
from src.backtest import calibracion, graficos
from src.backtest.informe import cargar_mercados, es_venta, guardar_csv
from src.estrategia.estructura import invertir
from src.estrategia.medidas import medir
from src.estrategia.senales import DIA, Mercado
from src.velas import Vela, agrupar

# Temporalidad, velas que se muestran: de la visión amplia a la entrada.
VISTAS = ((14400, 90), (3600, 120), (1800, 120), (900, 120), (300, 120), (60, 120))
DIAS = 90
ACTIVO = "BOOM500"
HISTORIA_MINIMA = 15 * 1440  # Minutos previos: 90 velas de 4H.
SEPARACION = 240  # Minutos mínimos entre dos casos, para que no se solapen.
# Temporalidades en las que se marca tendencia y fuerza.
ETIQUETADAS = {DIA: "1D", 14400: "4H", 3600: "1H", 1800: "30m", 900: "15m", 300: "5m", 60: "1m"}
CAMPOS = [f"{tf}_{c}" for tf in calibracion.TEMPORALIDADES for c in ("dir", "fuerza")]
DESCRIPCIONES = [f"{tf}_desc" for tf in calibracion.TEMPORALIDADES]
COLUMNAS = [c for tf in calibracion.TEMPORALIDADES for c in (f"{tf}_dir", f"{tf}_fuerza", f"{tf}_desc")]

GUION = """
const incrustado = document.getElementById("guardado");
const guardado = JSON.parse(incrustado.textContent);
// Cada copia guardada usa su propio hueco: no se mezcla con lo que ya tenga este navegador.
const hueco = copia => "revision-momentos-" + SEMILLA + (copia ? "-" + copia : "");
let clave = hueco(guardado.copia);
let datos = guardado.datos;
try { datos = JSON.parse(localStorage.getItem(clave)) || datos; } catch (e) {}
function bajar(nombre, tipo, texto) {
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(new Blob([texto], { type: tipo }));
  enlace.download = nombre;
  enlace.click();
}
function guardar() {
  try { localStorage.setItem(clave, JSON.stringify(datos)); } catch (e) {}
  const valores = Object.values(datos);
  const tendencias = valores.reduce((n, d) => n + CAMPOS.filter(c => c.endsWith("dir") && d[c]).length, 0);
  document.getElementById("avance").textContent =
    tendencias + " de " + TOTAL * CAMPOS.length / 2 + " tendencias marcadas";
}
document.querySelectorAll("section").forEach(caso => {
  const id = caso.dataset.id;
  const campos = caso.querySelectorAll("[data-campo]");
  if (datos[id]) campos.forEach(c => { c.value = datos[id][c.dataset.campo] || ""; });
  caso.addEventListener("input", () => {
    datos[id] = {};
    campos.forEach(c => { datos[id][c.dataset.campo] = c.value; });
    guardar();
  });
});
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
  const aviso = document.getElementById("avance");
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
"""

ESTILO_EXTRA = """
label { margin-right:18px; } select { font:inherit; margin-left:6px; } textarea { width:100%; box-sizing:border-box;
  margin-top:8px; background:var(--fondo); color:var(--texto); border:1px solid var(--rejilla);
  font:inherit; padding:6px; }
footer { position:sticky; bottom:0; background:var(--fondo); padding:10px 0;
  border-top:1px solid var(--rejilla); } button { font:inherit; padding:6px 14px; }
"""


def elegir_momentos(mercado: Mercado, cantidad: int, semilla: int) -> list[int]:
    """Posiciones de vela de 1m al azar, con historia suficiente y separadas entre sí."""
    azar = random.Random(semilla)
    candidatos = list(range(HISTORIA_MINIMA, len(mercado.minutos)))
    azar.shuffle(candidatos)
    elegidos: list[int] = []
    for indice in candidatos:
        if all(abs(indice - otro) >= SEPARACION for otro in elegidos):
            elegidos.append(indice)
            if len(elegidos) == cantidad:
                break
    return sorted(elegidos)


def velas_visibles(
    mercado: Mercado, simbolo: str, indice: int, diarias: list[Vela]
) -> dict[int, list[Vela]]:
    """Lo que se sabía antes de la vela de 1m en la posición `indice`, a precios reales."""
    visto = mercado.minutos[:indice]
    reales = invertir(visto) if es_venta(simbolo) else visto
    # En 1D, los días ya cerrados y el de hoy construido con lo visto hasta ahora.
    hoy = agrupar(reales, DIA, base=DIA)[-1]
    visibles = {DIA: [*(d for d in diarias if d.epoch < hoy.epoch), hoy][-DIAS:]}
    for granularidad, cantidad in VISTAS:
        # base=granularidad conserva la vela que todavía se está formando.
        visibles[granularidad] = agrupar(reales, granularidad, base=granularidad)[-cantidad:]
    return visibles


def casillas(tf: str) -> str:
    def lista(campo: str, titulo: str, opciones: list[tuple[str, str]]) -> str:
        elementos = "".join(f'<option value="{v}">{n}</option>' for v, n in [("", "—"), *opciones])
        return f'<label>{titulo}<select data-campo="{tf}_{campo}">{elementos}</select></label>'

    return (
        "<p>"
        + lista("dir", f"Tendencia {tf}", [(d, d) for d in ("alcista", "bajista", "lateral")])
        + lista("fuerza", "Fuerza", [("1", "1 débil"), ("2", "2 media"), ("3", "3 fuerte")])
        + "</p>"
        + f'<textarea rows="2" data-campo="{tf}_desc" '
        f'placeholder="Describe lo que ves en {tf} (opcional)"></textarea>'
    )


def graficos_hasta_entrar(
    mercado: Mercado, simbolo: str, indice: int, diarias: list[Vela]
) -> str:
    """Un gráfico por temporalidad, con sus casillas de tendencia."""
    partes = []
    for granularidad, velas in velas_visibles(mercado, simbolo, indice, diarias).items():
        partes.append(f"<h3>{graficos.TEMPORALIDADES[granularidad]}</h3>")
        partes.append(graficos.dibujar(velas, granularidad, [], [], []))
        if granularidad in ETIQUETADAS:
            partes.append(casillas(ETIQUETADAS[granularidad]))
    return "".join(partes)


def medir_caso(mercado: Mercado, simbolo: str, indice: int, diarias: list[Vela]) -> list[dict]:
    """Medidas de lo que se ve en el caso, para cada ventana posible. No salen en la página."""
    visibles = velas_visibles(mercado, simbolo, indice, diarias)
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


def pagina(simbolo: str, mercado: Mercado, casos: list[int], diarias: list[Vela], semilla: int) -> str:
    secciones = []
    for numero, indice in enumerate(casos, 1):
        clave = escape(identificador(simbolo, mercado, indice))
        secciones.append(
            f'<section data-id="{clave}"><h2>Caso {numero} · {escape(simbolo)}</h2>'
            f"{graficos_hasta_entrar(mercado, simbolo, indice, diarias)}</section>"
        )
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Revisión a ciegas</title><style>{graficos.ESTILO}{ESTILO_EXTRA}</style></head>"
        f"<body><h1>Revisión a ciegas · {escape(simbolo)}</h1><p>Cada caso es un momento al azar: "
        "los gráficos se cortan ahí y no se ve qué pasó después. No busques esas fechas en MT5 ni en "
        "Deriv. Las respuestas se van guardando solo en este navegador, no dentro de este archivo. "
        "Para meterlas en el archivo (y poder pasarlo), pulsa <b>Guardar en el archivo</b> y, la "
        "primera vez, elige este mismo archivo y acepta reemplazarlo. Al terminar, pulsa "
        "<b>Descargar respuestas</b>.</p>"
        "<p>Bajo cada gráfico marca la <b>tendencia del precio</b> (alcista = sube) y su "
        "<b>fuerza</b> de 1 a 3, mirando el tramo que tú mirarías, y describe con tus palabras el escenario que ves en esa temporalidad.</p>"
        f"{''.join(secciones)}"
        '<footer><button id="descargar">Descargar respuestas</button> '
        '<button id="copia">Guardar en el archivo</button> <span id="avance"></span></footer>'
        '<script type="application/json" id="guardado">{"copia": "", "datos": {}}</script>'
        f"<script>const SEMILLA = {json.dumps(semilla)}, TOTAL = {len(casos)}, "
        f"CAMPOS = {json.dumps(CAMPOS)}, COLUMNAS = {json.dumps(COLUMNAS)};"
        f"{GUION}</script></body></html>"
    )


def carpeta(raiz: Path) -> Path:
    return raiz / "datos" / "revision"


def apartar_respuestas(pagina_anterior: Path) -> Path | None:
    """Si la página tiene respuestas dentro, la renombra para no sobrescribirlas."""
    if not pagina_anterior.exists():
        return None
    texto = pagina_anterior.read_text(encoding="utf-8")
    hueco = re.search(r'id="guardado">(.*?)</script>', texto, re.DOTALL)
    if not hueco or not json.loads(hueco[1])["datos"]:
        return None
    marca = json.loads(hueco[1])["copia"]
    return pagina_anterior.replace(pagina_anterior.with_name(f"revision-respondida-{marca}.html"))


def preparar(raiz: Path, config: dict, cantidad: int, semilla: int, simbolo: str = ACTIVO) -> None:
    mercados, _ = cargar_mercados(raiz, config)
    if simbolo not in mercados:
        raise SystemExit(f"No hay datos de {simbolo}. Ejecuta antes: python -m src descargar")
    mercado = mercados[simbolo]
    diarias = historico.cargar(historico.ruta_historico(raiz, simbolo, DIA))
    casos = elegir_momentos(mercado, cantidad, semilla)
    destino = carpeta(raiz)
    destino.mkdir(parents=True, exist_ok=True)
    if apartada := apartar_respuestas(destino / "revision.html"):
        print(f"La página anterior tenía respuestas; se conserva en {apartada}")
    (destino / "revision.html").write_text(
        pagina(simbolo, mercado, casos, diarias, semilla), encoding="utf-8"
    )
    guardar_csv(
        destino / "medidas.csv",
        [fila for indice in casos for fila in medir_caso(mercado, simbolo, indice, diarias)],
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
