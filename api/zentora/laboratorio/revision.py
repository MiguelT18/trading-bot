"""Revisión a ciegas: Miguel marca la tendencia de momentos al azar de un activo, sin ver el futuro."""

import csv
import json
import random
import re
from bisect import bisect_left
from html import escape
from pathlib import Path

from zentora.analisis.estructura import invertir
from zentora.analisis.medidas import medir
from zentora.analisis.senales import Mercado
from zentora.laboratorio import calibracion, graficos
from zentora.laboratorio.informe import cargar_mercados, es_venta, guardar_csv
from zentora.laboratorio.tramos import limites
from zentora.mercado.velas import Vela, agrupar

# Temporalidad, velas que se muestran: de la visión amplia a la entrada.
VISTAS = ((3600, 120), (900, 120), (300, 120), (60, 120))
ACTIVO = "BOOM500"
HISTORIA_MINIMA = 5 * 1440  # Minutos previos: 120 velas de 1H.
SEPARACION = 1440  # Minutos mínimos entre dos casos, para que no se parezcan.
DIRECCIONES = ("alcista", "bajista", "lateral")
# Temporalidades en las que se marca tendencia y fuerza.
ETIQUETADAS = {3600: "1H", 900: "15m", 300: "5m", 60: "1m"}
CAMPOS = [f"{tf}_{c}" for tf in calibracion.TEMPORALIDADES for c in ("dir", "fuerza")]
DESCRIPCIONES = [f"{tf}_desc" for tf in calibracion.TEMPORALIDADES]
# Tramos de config.yaml de los que se sacan casos. La reserva nunca (DEC-026): se mira una vez, al final.
TRAMOS_REVISABLES = ("entrenamiento", "validacion")
COLUMNAS = [c for tf in calibracion.TEMPORALIDADES for c in (f"{tf}_dir", f"{tf}_fuerza", f"{tf}_desc")]

# El guion y el estilo de la página van en sus archivos y se incrustan al generarla.
GUION = Path(__file__).with_name("revision.js").read_text(encoding="utf-8")
ESTILO_EXTRA = Path(__file__).with_name("revision.css").read_text(encoding="utf-8")


def rango_del_tramo(mercado: Mercado, config: dict, tramo: str) -> tuple[int, int]:
    """Primera y última (+1) vela de 1m del tramo. La reserva no se puede revisar."""
    if tramo not in TRAMOS_REVISABLES:
        raise ValueError(
            f"No se pueden sacar casos del tramo {tramo!r}: solo de {', '.join(TRAMOS_REVISABLES)}. "
            "La reserva se mira una sola vez, al final (DEC-026)."
        )
    desde, hasta = limites(config)[tramo]
    return bisect_left(mercado.epochs, desde), bisect_left(mercado.epochs, hasta)


def elegir_momentos(
    mercado: Mercado, cantidad: int, semilla: int, rango: tuple[int, int] | None = None
) -> list[int]:
    """Posiciones de vela de 1m al azar dentro de `rango`, separadas entre sí y en orden mezclado."""
    azar = random.Random(semilla)
    desde, hasta = rango or (0, len(mercado.minutos))
    primero = max(HISTORIA_MINIMA, desde)
    tramo = min(len(mercado.minutos), hasta) - 1 - primero
    if tramo < 0:
        return []
    cantidad = min(cantidad, tramo // SEPARACION + 1)
    # Se reparte al azar lo que sobra tras reservar la separación: así siempre caben todos.
    sobrante = tramo - (cantidad - 1) * SEPARACION
    huecos = sorted(azar.randint(0, sobrante) for _ in range(cantidad))
    elegidos = [primero + h + n * SEPARACION for n, h in enumerate(huecos)]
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

    def opciones(campo: str, titulo: str, valores: list[tuple[str, str, str]]) -> str:
        botones = "".join(
            f'<label class="opcion"><input type="radio" name="c{numero}-{tf}_{campo}" '
            f'value="{valor}" data-campo="{tf}_{campo}"><span>{nombre}</span><kbd>{tecla}</kbd></label>'
            for valor, nombre, tecla in valores
        )
        return f"<fieldset><legend>{titulo}</legend>{botones}</fieldset>"

    return (
        '<div class="marcas">'
        + opciones("dir", f"Tendencia {tf}", [(d, d, d[0].upper()) for d in DIRECCIONES])
        + opciones("fuerza", "Fuerza", [("1", "débil", "1"), ("2", "media", "2"), ("3", "fuerte", "3")])
        + '<button type="button" class="borrar">Borrar marcas</button>'
        + f'<textarea rows="5" data-campo="{tf}_desc" aria-label="Descripción de {tf}" '
        f'placeholder="Describe lo que ves en {tf}"></textarea></div>'
    )


def graficos_hasta_entrar(mercado: Mercado, simbolo: str, indice: int, numero: int = 1) -> str:
    """Una pestaña por temporalidad, con su gráfico y sus casillas."""
    pestanas, paneles = [], []
    for orden, (granularidad, velas) in enumerate(velas_visibles(mercado, simbolo, indice).items()):
        tf = ETIQUETADAS[granularidad]
        marca = f"p{numero}-{tf}"
        pestanas.append(
            f'<button type="button" role="tab" id="{marca}" data-tf="{tf}" '
            f'aria-selected="{"false" if orden else "true"}"><strong>{tf}</strong>'
            '<span class="marcado"></span><span class="falta"></span></button>'
        )
        dibujo = graficos.dibujar(velas, granularidad, [], [], [], alto=500, margen_derecho=8)
        paneles.append(
            f'<div role="tabpanel" aria-labelledby="{marca}"{" hidden" if orden else ""}>'
            f'<div class="grafico">{dibujo}</div>{casillas(tf, numero)}</div>'
        )
    return (
        f'<div class="pestanas" role="tablist" aria-label="Temporalidad del caso {numero}">'
        f"{''.join(pestanas)}</div>{''.join(paneles)}"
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


AYUDA = (
    '<aside id="ayuda" popover aria-labelledby="titulo-ayuda"><h2 id="titulo-ayuda">Cómo se rellena'
    "</h2><p>Cada caso es un momento al azar: los gráficos se cortan ahí y no se ve qué pasó "
    "después. No busques esas fechas en MT5 ni en Deriv.</p><p>En cada temporalidad marca la "
    "<b>tendencia del precio</b> (alcista = sube) y su <b>fuerza</b> de 1 a 3, mirando el tramo que "
    "tú mirarías, y describe con tus palabras el escenario que ves. Un caso se pone en verde cuando las 4 "
    "temporalidades tienen tendencia, fuerza y descripción (en lateral no hace falta la fuerza).</p><p>Las respuestas se van "
    "guardando solo en este navegador. Para meterlas en el archivo (y poder pasarlo), pulsa "
    "<b>Guardar en el archivo</b> y, la primera vez, elige este mismo archivo y acepta reemplazarlo. "
    "Al terminar, pulsa <b>Descargar respuestas</b>.</p>"
    "<p><b>Atajos:</b> <kbd>A</kbd> alcista, <kbd>B</kbd> bajista, <kbd>L</kbd> lateral, "
    "<kbd>1</kbd> <kbd>2</kbd> <kbd>3</kbd> fuerza, <kbd>←</kbd> <kbd>→</kbd> cambiar de caso. Al "
    "escribir no actúan; pulsa <kbd>Esc</kbd> para salir de la descripción.</p>"
    '<button type="button" popovertarget="ayuda" popovertargetaction="hide">Cerrar</button></aside>'
)


def pagina(simbolo: str, mercado: Mercado, casos: list[int], semilla: int, tramo: str = "") -> str:
    secciones, numeros = [], []
    puntos = f'<span class="puntos">{"<i></i>" * len(ETIQUETADAS)}</span>'
    for numero, indice in enumerate(casos, 1):
        clave = escape(identificador(simbolo, mercado, indice))
        oculto = " hidden" if numero > 1 else ""
        secciones.append(
            f'<section data-id="{clave}" aria-label="Caso {numero}"{oculto}>'
            f"{graficos_hasta_entrar(mercado, simbolo, indice, numero)}</section>"
        )
        numeros.append(f'<button type="button">{numero}{puntos}</button>')
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Revisión a ciegas</title><style>{graficos.ESTILO}\n{ESTILO_EXTRA}</style></head>"
        f'<body><header class="barra"><h1>Revisión a ciegas<span>{escape(" · ".join(filter(None, (simbolo, tramo))))}</span></h1>'
        '<span id="aviso" role="status"></span>'
        '<button type="button" class="fantasma" popovertarget="ayuda">Cómo se rellena</button>'
        '<button type="button" id="descargar">Descargar respuestas</button>'
        '<button type="button" id="copia" class="principal">Guardar en el archivo</button></header>'
        f'<div class="progreso"><div id="segmentos" aria-hidden="true">{"<span></span>" * len(casos)}'
        '</div><span id="avance"></span></div>'
        f"<main>{''.join(secciones)}</main>"
        '<nav class="pildora" aria-label="Casos">'
        '<button type="button" id="anterior" aria-label="Caso anterior" title="Caso anterior (←)">‹</button>'
        '<button type="button" id="abrir" popovertarget="casos" title="Ver todos los casos">'
        '<span id="actual"></span> ▴</button>'
        '<button type="button" id="siguiente" aria-label="Caso siguiente" title="Caso siguiente (→)">›</button></nav>'
        f'<div id="casos" popover aria-label="Todos los casos"><div id="numeros">{"".join(numeros)}'
        f"</div></div>{AYUDA}"
        '<script type="application/json" id="guardado">{"copia": "", "datos": {}}</script>'
        f"<script>const SEMILLA = {json.dumps(semilla)}, TRAMO = {json.dumps(tramo)}, TOTAL = {len(casos)}, "
        f"CAMPOS = {json.dumps(CAMPOS)}, COLUMNAS = {json.dumps(COLUMNAS)};"
        f"\n{GUION}</script></body></html>"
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
    destino = pagina_anterior.with_name(f"{pagina_anterior.stem}-respondida-{guardado['copia']}.html")
    return pagina_anterior.replace(destino)


def conservar_respuestas(anterior: str, nueva: str) -> str:
    """Pasa a la página nueva las respuestas de la anterior, solo si son de los mismos casos."""
    bloque, guardado = leer_guardado(anterior)
    casos = set(re.findall(r'<section data-id="([^"]+)"', nueva))
    if not guardado["datos"] or not set(guardado["datos"]) <= casos:
        return nueva
    return nueva.replace(leer_guardado(nueva)[0], bloque, 1)


def preparar(
    raiz: Path,
    config: dict,
    cantidad: int,
    semilla: int,
    simbolo: str = ACTIVO,
    tramo: str = "entrenamiento",
) -> None:
    """Crea `revision_<tramo>.html` y `medidas_<tramo>.csv`; no toca las páginas de otros tramos."""
    mercados, _ = cargar_mercados(raiz, config)
    if simbolo not in mercados:
        raise SystemExit(f"No hay datos de {simbolo}. Ejecuta antes: python -m zentora descargar")
    mercado = mercados[simbolo]
    try:
        rango = rango_del_tramo(mercado, config, tramo)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    casos = elegir_momentos(mercado, cantidad, semilla, rango)
    destino = carpeta(raiz)
    destino.mkdir(parents=True, exist_ok=True)
    archivo = destino / f"revision_{tramo}.html"
    nueva = pagina(simbolo, mercado, casos, semilla, tramo)
    if apartada := apartar_respuestas(archivo):
        nueva = conservar_respuestas(apartada.read_text(encoding="utf-8"), nueva)
        print(f"La página anterior tenía respuestas; se conserva en {apartada}")
    archivo.write_text(nueva, encoding="utf-8")
    guardar_csv(
        destino / f"medidas_{tramo}.csv",
        [fila for indice in casos for fila in medir_caso(mercado, simbolo, indice)],
    )
    print(f"{len(casos)} casos de {simbolo} ({tramo}). Ábrelo en el navegador: {archivo}")


def leer(archivo: Path) -> list[dict]:
    """Filas de un CSV, o las respuestas guardadas dentro de una página HTML."""
    if archivo.suffix == ".html":
        datos = leer_guardado(archivo.read_text(encoding="utf-8"))[1]["datos"]
        return [{"id": caso, **respuestas} for caso, respuestas in datos.items()]
    with archivo.open(newline="", encoding="utf-8-sig") as entrada:
        return list(csv.DictReader(entrada))


def corregir(raiz: Path, respuestas: Path) -> None:
    # medidas.csv es de la primera página; cada tramo tiene su medidas_<tramo>.csv.
    medidas = sorted(carpeta(raiz).glob("medidas*.csv"))
    if not medidas or not respuestas.exists():
        raise SystemExit("Faltan las medidas (python -m zentora revisar) o el archivo de respuestas.")
    print("Tendencia: fórmulas ajustadas a lo que marcaste")
    filas = [fila for archivo in medidas for fila in leer(archivo)]
    print("\n".join(calibracion.informe(leer(respuestas), filas)))
