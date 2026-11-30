"""Revisión a ciegas: Miguel decide sin ver el desenlace y después se comparan sus decisiones."""

import csv
import json
import random
from html import escape
from pathlib import Path

from src import velas as historico
from src.backtest import calibracion, graficos
from src.backtest.informe import cargar_mercados, es_venta, guardar_csv
from src.backtest.simulador import resolver
from src.estrategia.estructura import invertir
from src.estrategia.medidas import medir
from src.estrategia.senales import DIA, Mercado, Senal, generar
from src.velas import Vela, agrupar

# Temporalidad, velas que se muestran: de la visión amplia a la entrada.
VISTAS = ((14400, 90), (1800, 120), (60, 120))
DIAS = 90
LIQUIDEZ = 1800
DECISIONES = ("entraria", "dudo", "no")
NOMBRES = {"entraria": "Entraría", "dudo": "Dudo", "no": "No entraría"}
# Temporalidades en las que además se marca tendencia y fuerza.
ETIQUETADAS = {DIA: "1D", 14400: "4H", 1800: "30m"}
CAMPOS = [f"{tf}_{c}" for tf in calibracion.TEMPORALIDADES for c in ("dir", "fuerza")]

GUION = """
const clave = "revision-" + SEMILLA;
let datos = {};
try { datos = JSON.parse(localStorage.getItem(clave)) || {}; } catch (e) {}
function guardar() {
  try { localStorage.setItem(clave, JSON.stringify(datos)); } catch (e) {}
  const valores = Object.values(datos);
  const hechos = valores.filter(d => d.decision).length;
  const tendencias = valores.reduce((n, d) => n + CAMPOS.filter(c => c.endsWith("dir") && d[c]).length, 0);
  document.getElementById("avance").textContent =
    hechos + " de " + TOTAL + " decididos · " + tendencias + " tendencias marcadas";
}
document.querySelectorAll("section").forEach(caso => {
  const id = caso.dataset.id;
  const nota = caso.querySelector("textarea");
  if (datos[id]) {
    nota.value = datos[id].nota || "";
    const marcada = caso.querySelector('input[value="' + datos[id].decision + '"]');
    if (marcada) marcada.checked = true;
    caso.querySelectorAll("select").forEach(s => { s.value = datos[id][s.dataset.campo] || ""; });
  }
  caso.addEventListener("input", () => {
    const marcada = caso.querySelector("input:checked");
    datos[id] = { decision: marcada ? marcada.value : "", nota: nota.value };
    caso.querySelectorAll("select").forEach(s => { datos[id][s.dataset.campo] = s.value; });
    guardar();
  });
});
document.getElementById("descargar").addEventListener("click", () => {
  const comillas = t => '"' + String(t).replace(/"/g, '""') + '"';
  const filas = [["id", "decision", "nota", ...CAMPOS].join(",")];
  for (const [id, d] of Object.entries(datos)) {
    filas.push([id, d.decision, d.nota, ...CAMPOS.map(c => d[c] || "")].map(comillas).join(","));
  }
  const enlace = document.createElement("a");
  enlace.href = URL.createObjectURL(new Blob([filas.join("\\n")], { type: "text/csv" }));
  enlace.download = "respuestas.csv";
  enlace.click();
});
guardar();
"""

ESTILO_EXTRA = """
label { margin-right:18px; cursor:pointer; } select { font:inherit; margin-left:6px; } textarea { width:100%; box-sizing:border-box;
  margin-top:8px; background:var(--fondo); color:var(--texto); border:1px solid var(--rejilla);
  font:inherit; padding:6px; }
footer { position:sticky; bottom:0; background:var(--fondo); padding:10px 0;
  border-top:1px solid var(--rejilla); } button { font:inherit; padding:6px 14px; }
"""


def elegir(mercados: dict[str, Mercado], cantidad: int, semilla: int) -> list[tuple[str, Senal]]:
    """Muestra al azar de entradas anticipadas, sin límites en dinero (para MT5)."""
    todas = [
        (simbolo, senal)
        for simbolo, mercado in mercados.items()
        for senal in generar(mercado, LIQUIDEZ, "anticipada", "2R")
        if resolver(mercado.minutos, senal)[2] != "fin_de_datos"
    ]
    return random.Random(semilla).sample(todas, min(cantidad, len(todas)))


def velas_visibles(
    mercado: Mercado, simbolo: str, senal: Senal, diarias: list[Vela]
) -> dict[int, list[Vela]]:
    """Lo que se sabía antes de la vela en la que se llena la orden, a precios reales."""
    visto = mercado.minutos[: senal.indice]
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
    )


def graficos_hasta_entrar(
    mercado: Mercado, simbolo: str, senal: Senal, diarias: list[Vela]
) -> str:
    """Un gráfico por temporalidad, con sus casillas de tendencia."""
    niveles = [
        (abs(senal.barrida.nivel), "zona", "Zona"),
        (abs(senal.barrida.extremo), "zona", "Giro anterior"),
        (abs(senal.entrada), "entrada", "Orden"),
        (abs(senal.stop), "stop", "Stop loss"),
        (abs(senal.objetivo), "objetivo", "Take profit"),
    ]
    partes = []
    for granularidad, velas in velas_visibles(mercado, simbolo, senal, diarias).items():
        propios = niveles if granularidad <= LIQUIDEZ else []
        partes.append(f"<h3>{graficos.TEMPORALIDADES[granularidad]}</h3>")
        partes.append(graficos.dibujar(velas, granularidad, propios, [], []))
        if granularidad in ETIQUETADAS:
            partes.append(casillas(ETIQUETADAS[granularidad]))
    return "".join(partes)


def medir_caso(mercado: Mercado, simbolo: str, senal: Senal, diarias: list[Vela]) -> list[dict]:
    """Medidas de lo que se ve en el caso, para cada ventana posible. No salen en la página."""
    visibles = velas_visibles(mercado, simbolo, senal, diarias)
    filas = []
    for granularidad, tf in ETIQUETADAS.items():
        for n in calibracion.VENTANAS:
            medidas = medir(visibles[granularidad][-n:])
            filas.append(
                {
                    "id": identificador(simbolo, senal),
                    "tf": tf,
                    "n": n,
                    **{campo: round(valor, 4) for campo, valor in medidas._asdict().items()},
                }
            )
    return filas


def identificador(simbolo: str, senal: Senal) -> str:
    return f"{simbolo}-{senal.momento}"


def pagina(
    mercados: dict[str, Mercado], casos: list[tuple[str, Senal]], diarias: dict, semilla: int
) -> str:
    secciones = []
    for numero, (simbolo, senal) in enumerate(casos, 1):
        clave = escape(identificador(simbolo, senal))
        botones = "".join(
            f'<label><input type="radio" name="{clave}" value="{d}"> {NOMBRES[d]}</label>'
            for d in DECISIONES
        )
        secciones.append(
            f'<section data-id="{clave}"><h2>Caso {numero} · {escape(simbolo)} · '
            f"{'VENTA' if es_venta(simbolo) else 'COMPRA'}</h2>"
            f"{graficos_hasta_entrar(mercados[simbolo], simbolo, senal, diarias[simbolo])}"
            f"<p>{botones}</p>"
            '<textarea rows="2" placeholder="¿Por qué? (opcional)"></textarea></section>'
        )
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Revisión a ciegas</title><style>{graficos.ESTILO}{ESTILO_EXTRA}</style></head>"
        "<body><h1>Revisión a ciegas</h1><p>Cada gráfico se corta justo antes de que se llene la "
        "orden: no se ve qué pasó después. Decide si entrarías y, si puedes, por qué. No busques "
        "esas fechas en MT5 ni en Deriv. Las respuestas se van guardando en este navegador. Al "
        "terminar, pulsa <b>Descargar respuestas</b>.</p>"
        "<p>Bajo los gráficos de 1D, 4H y 30m marca la <b>tendencia del precio</b> (alcista "
        "= sube, también en Crash) y su <b>fuerza</b> de 1 a 3, mirando el tramo que tú mirarías.</p>"
        f"{''.join(secciones)}"
        '<footer><button id="descargar">Descargar respuestas</button> <span id="avance"></span>'
        f"</footer><script>const SEMILLA = {json.dumps(semilla)}, TOTAL = {len(casos)}, "
        f"CAMPOS = {json.dumps(CAMPOS)};"
        f"{GUION}</script></body></html>"
    )


def carpeta(raiz: Path) -> Path:
    return raiz / "datos" / "revision"


def preparar(raiz: Path, config: dict, cantidad: int, semilla: int) -> None:
    mercados, _ = cargar_mercados(raiz, config)
    if not mercados:
        raise SystemExit("No hay datos. Ejecuta antes: python -m src descargar")
    casos = elegir(mercados, cantidad, semilla)
    destino = carpeta(raiz)
    destino.mkdir(parents=True, exist_ok=True)
    diarias = {
        s: historico.cargar(historico.ruta_historico(raiz, s, DIA)) for s in mercados
    }
    (destino / "revision.html").write_text(
        pagina(mercados, casos, diarias, semilla), encoding="utf-8"
    )
    soluciones = []
    for simbolo, senal in casos:
        _, salida, motivo = resolver(mercados[simbolo].minutos, senal)
        soluciones.append(
            {
                "id": identificador(simbolo, senal),
                "motivo": motivo,
                # En veces el riesgo (distancia al stop), sin comisión.
                "r": round((salida - senal.entrada) / (senal.entrada - senal.stop), 3),
            }
        )
    guardar_csv(destino / "soluciones.csv", soluciones)
    medidas = [
        fila
        for simbolo, senal in casos
        for fila in medir_caso(mercados[simbolo], simbolo, senal, diarias[simbolo])
    ]
    guardar_csv(destino / "medidas.csv", medidas)
    print(f"{len(casos)} casos. Ábrelo en el navegador: {destino / 'revision.html'}")


def resumir(respuestas: list[dict], soluciones: list[dict]) -> list[str]:
    """Aciertos y resultado medio según lo que se decidió."""
    resultado = {s["id"]: float(s["r"]) for s in soluciones}
    grupos = {d: [] for d in DECISIONES}
    for fila in respuestas:
        if fila["decision"] in grupos and fila["id"] in resultado:
            grupos[fila["decision"]].append(resultado[fila["id"]])
    grupos_con_total = {**{NOMBRES[d]: v for d, v in grupos.items()},
                        "Todos los casos de la página": list(resultado.values())}
    lineas = []
    for nombre, valores in grupos_con_total.items():
        if not valores:
            lineas.append(f"{nombre}: ningún caso")
            continue
        ganadas = sum(v > 0 for v in valores)
        lineas.append(
            f"{nombre}: {len(valores)} casos, {ganadas} ganadores "
            f"({100 * ganadas / len(valores):.0f} %), media {sum(valores) / len(valores):+.2f} "
            "veces el riesgo"
        )
    return lineas


def leer(archivo: Path) -> list[dict]:
    with archivo.open(newline="", encoding="utf-8-sig") as entrada:
        return list(csv.DictReader(entrada))


def corregir(raiz: Path, respuestas: Path) -> None:
    soluciones = carpeta(raiz) / "soluciones.csv"
    if not soluciones.exists() or not respuestas.exists():
        raise SystemExit("Faltan las soluciones (python -m src revisar) o el archivo de respuestas.")
    filas = leer(respuestas)
    print("\n".join(resumir(filas, leer(soluciones))))
    print("Con menos de 30 casos en un grupo, la diferencia puede ser pura suerte.")
    medidas = carpeta(raiz) / "medidas.csv"
    if medidas.exists():
        print("\nTendencia: fórmulas ajustadas a lo que marcaste")
        print("\n".join(calibracion.informe(filas, leer(medidas))))
