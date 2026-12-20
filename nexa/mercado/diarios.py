"""Cierres diarios de varios mercados (E9.1): Binance, Yahoo Finance y Reserva Federal, sin cuenta ni claves."""

import csv
import html
import json
import re
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

BINANCE = "https://data-api.binance.vision/api/v3/klines"
YAHOO = "https://query1.finance.yahoo.com/v8/finance/chart"
FED = "https://www.federalreserve.gov/releases/h10/hist"
ORIGEN = datetime(1970, 1, 1, tzinfo=UTC)
# Yahoo da el desfase horario de hoy: en verano, una marca de medianoche caería en la víspera.
HOLGURA_HORARIA = 2 * 3600

# Devuelve el contenido de una URL, o None si no existe (404).
Obtener = Callable[[str], bytes | None]
Serie = list[tuple[date, float]]


def obtener_http(url: str) -> bytes | None:
    peticion = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(peticion, timeout=60) as respuesta:
            return respuesta.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def _segundos(dia: date) -> int:
    return int((datetime(dia.year, dia.month, dia.day, tzinfo=UTC) - ORIGEN).total_seconds())


def _pedir(obtener: Obtener, url: str) -> bytes:
    contenido = obtener(url)
    if contenido is None:
        raise OSError(f"No existe: {url}")
    return contenido


def binance(simbolo: str, fin: date, obtener: Obtener) -> Serie:
    """Velas diarias de spot, de 1.000 en 1.000."""
    desde, limite = 0, (_segundos(fin) + 86400) * 1000 - 1
    serie: Serie = []
    while desde <= limite:
        url = f"{BINANCE}?symbol={simbolo}&interval=1d&startTime={desde}&endTime={limite}&limit=1000"
        filas = json.loads(_pedir(obtener, url))
        if not filas:
            break
        serie += [((ORIGEN + timedelta(milliseconds=f[0])).date(), float(f[4])) for f in filas]
        desde = filas[-1][0] + 86_400_000
    return serie


def yahoo(simbolo: str, fin: date, obtener: Obtener) -> Serie:
    """La fecha es la de la plaza del mercado. Los días sin cierre se omiten."""
    url = f"{YAHOO}/{quote(simbolo)}?period1=-2208988800&period2={_segundos(fin) + 86400}&interval=1d"
    resultado = json.loads(_pedir(obtener, url))["chart"]["result"][0]
    desfase = resultado["meta"].get("gmtoffset", 0)
    cierres = resultado["indicators"]["quote"][0]["close"]
    return [
        ((ORIGEN + timedelta(seconds=marca + desfase + HOLGURA_HORARIA)).date(), float(cierre))
        for marca, cierre in zip(resultado["timestamp"], cierres, strict=True)
        if cierre is not None
    ]


def leer_fed(pagina: str) -> Serie:
    """Filas «fecha, valor» de una página histórica de H.10. «ND» (sin dato) se omite."""
    serie: Serie = []
    for cabecera, celda in re.findall(r"<th\b[^>]*>((?:(?!</th>).)*)</th>\s*<td\b[^>]*>(.*?)</td>", pagina, re.DOTALL):
        dia, valor = (
            re.sub(r"\s", "", html.unescape(re.sub(r"<[^>]+>", "", x))) for x in (cabecera, celda)
        )
        try:
            serie.append((datetime.strptime(dia, "%d-%b-%y").date(), float(valor)))
        except ValueError:
            continue
    return serie


def fed(moneda: str, obtener: Obtener) -> Serie:
    """Tres páginas: 1971-1989, 1990-1999 y desde 2000. El euro no tiene la primera."""
    serie: Serie = []
    for decada in ("89", "96", "00"):
        contenido = obtener(f"{FED}/dat{decada}_{moneda}.htm")
        if contenido is not None:
            serie += leer_fed(contenido.decode("utf-8", errors="replace"))
    return serie


def recortar(serie: Serie, fin: date) -> Serie:
    """Ordena, quita repetidos y cierres de cero o menos, y nada posterior a `fin`."""
    return sorted({d: c for d, c in serie if d <= fin and c > 0}.items())


def ruta(raiz: Path, nombre: str) -> Path:
    return raiz / "datos" / "historico" / f"diario_{nombre.replace(' ', '_')}.csv"


def descargar(raiz: Path, mercados: dict, fin: date, obtener: Obtener = obtener_http) -> list[str]:
    """Guarda cada mercado hasta `fin` (la reserva no se guarda). Devuelve los que fallan."""
    fuentes = {
        "binance": lambda simbolo: binance(simbolo, fin, obtener),
        "yahoo": lambda simbolo: yahoo(simbolo, fin, obtener),
        "fed": lambda simbolo: fed(simbolo, obtener),
    }
    fallos = []
    for nombre, datos in mercados.items():
        try:
            serie = recortar(fuentes[datos["fuente"]](datos["codigo"]), fin)
            if not serie:
                raise OSError("sin datos")
        except (OSError, ValueError, KeyError) as error:
            fallos.append(f"{nombre}: {error}")
            continue
        archivo = ruta(raiz, nombre)
        archivo.parent.mkdir(parents=True, exist_ok=True)
        with archivo.open("w", newline="", encoding="utf-8") as salida:
            escritor = csv.writer(salida)
            escritor.writerow(("fecha", "cierre"))
            escritor.writerows((d.isoformat(), c) for d, c in serie)
        print(f"{nombre:<12} {len(serie):>6} días  {serie[0][0]} a {serie[-1][0]}", flush=True)
    return fallos


def cargar(raiz: Path, nombre: str, fin: date) -> Serie:
    archivo = ruta(raiz, nombre)
    if not archivo.exists():
        raise SystemExit(f"Faltan los datos de {nombre}: ejecuta `python -m nexa descargar-multiactivo`.")
    with archivo.open(encoding="utf-8") as entrada:
        filas = list(csv.reader(entrada))[1:]
    return recortar([(date.fromisoformat(d), float(c)) for d, c in filas], fin)
