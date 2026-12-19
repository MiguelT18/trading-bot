"""Datos públicos de futuros de Binance (data.binance.vision): velas y funding, sin cuenta ni claves."""

import csv
import hashlib
import io
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable
from datetime import UTC, date, datetime
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

from nexa.mercado import velas
from nexa.mercado.velas import Vela

BASE = "https://data.binance.vision/data/futures/um/monthly"
INTERVALOS = {60: "1m", 300: "5m", 900: "15m", 3600: "1h", 14400: "4h", 86400: "1d"}
MAXIMO_FALLOS_SEGUIDOS = 2

# Devuelve el contenido de una URL, o None si no existe (404).
Obtener = Callable[[str], bytes | None]


class Funding(NamedTuple):
    epoch: int  # Momento del cobro, en segundos UTC (redondeado al minuto).
    tasa: float  # Fracción del nominal: positiva, el comprador paga y el vendedor cobra.


class ErrorBinance(Exception):
    pass


def url_velas(simbolo: str, granularidad: int, anio: int, mes: int) -> str:
    intervalo = INTERVALOS[granularidad]
    return f"{BASE}/klines/{simbolo}/{intervalo}/{simbolo}-{intervalo}-{anio}-{mes:02d}.zip"


def url_funding(simbolo: str, anio: int, mes: int) -> str:
    return f"{BASE}/fundingRate/{simbolo}/{simbolo}-fundingRate-{anio}-{mes:02d}.zip"


def ruta_funding(raiz: Path, simbolo: str) -> Path:
    return raiz / "datos" / "historico" / f"{simbolo}_funding.csv"


def meses(desde: str, hoy: date) -> list[tuple[int, int]]:
    """Meses completos desde `desde` («AAAA-MM») hasta el anterior al de `hoy`, que aún no ha terminado."""
    anio, mes = (int(x) for x in str(desde).split("-")[:2])
    resultado = []
    while (anio, mes) < (hoy.year, hoy.month):
        resultado.append((anio, mes))
        anio, mes = (anio + 1, 1) if mes == 12 else (anio, mes + 1)
    return resultado


def _a_segundos(marca: str) -> int:
    """Binance da milisegundos (y en algunos archivos nuevos, microsegundos)."""
    valor = int(marca)
    return valor // 1_000_000 if valor >= 10**15 else valor // 1000


def _filas(texto: str) -> list[list[str]]:
    """Filas del CSV sin la cabecera, que algunos archivos traen y otros no."""
    return [f for f in csv.reader(io.StringIO(texto)) if f and f[0].strip().isdigit()]


def leer_velas(texto: str) -> list[Vela]:
    return [Vela(_a_segundos(f[0]), *(float(x) for x in f[1:5])) for f in _filas(texto)]


def leer_funding(texto: str) -> list[Funding]:
    """Columnas: calc_time, funding_interval_hours, last_funding_rate."""
    return [Funding(round(_a_segundos(f[0]) / 60) * 60, float(f[-1])) for f in _filas(texto)]


def descomprimir(contenido: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(contenido)) as archivo:
        nombres = [n for n in archivo.namelist() if n.endswith(".csv")]
        if len(nombres) != 1:
            raise ErrorBinance(f"Se esperaba un CSV en el zip y hay {len(nombres)}.")
        return archivo.read(nombres[0]).decode("utf-8")


def comprobar_suma(contenido: bytes, suma: bytes | None, url: str) -> None:
    """data.binance.vision publica el SHA-256 de cada zip en `<url>.CHECKSUM`."""
    if suma is None:
        raise ErrorBinance(f"Falta la suma de control de {url}.")
    esperada = suma.decode("utf-8").split()[0].lower()
    if hashlib.sha256(contenido).hexdigest() != esperada:
        raise ErrorBinance(f"La suma de control de {url} no coincide.")


def obtener_http(url: str) -> bytes | None:
    peticion = urllib.request.Request(url, headers={"User-Agent": "nexa"})
    try:
        with urllib.request.urlopen(peticion, timeout=60) as respuesta:
            return respuesta.read()
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise


def bajar_mes(obtener: Obtener, url: str) -> str | None:
    """CSV de un mes, comprobado con su suma; None si Binance no tiene ese archivo."""
    contenido = obtener(url)
    if contenido is None:
        return None
    comprobar_suma(contenido, obtener(url + ".CHECKSUM"), url)
    return descomprimir(contenido)


def huecos(lista: list[Vela], granularidad: int) -> list[tuple[int, int]]:
    """(epoch anterior, epoch siguiente) donde faltan velas."""
    return [
        (a.epoch, b.epoch) for a, b in pairwise(lista) if b.epoch - a.epoch != granularidad
    ]


def guardar_funding(archivo: Path, lista: list[Funding]) -> None:
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        escritor = csv.writer(salida)
        escritor.writerow(Funding._fields)
        escritor.writerows(lista)


def cargar_funding(archivo: Path) -> list[Funding]:
    with archivo.open(newline="", encoding="utf-8") as entrada:
        return [Funding(int(f["epoch"]), float(f["tasa"])) for f in csv.DictReader(entrada)]


def _mes_de(epoch: int) -> tuple[int, int]:
    dia = datetime.fromtimestamp(epoch, UTC)
    return dia.year, dia.month


def _guardar(
    archivo_velas: Path,
    guardadas: list[Vela],
    nuevas: list[Vela],
    archivo_funding: Path,
    cobros: list[Funding],
) -> tuple[list[Vela], list[Funding]]:
    """Une lo nuevo a lo guardado, sin duplicados y en orden, y lo escribe."""
    if nuevas or not archivo_velas.exists():
        guardadas = velas.unir(guardadas, nuevas, 0)
        if guardadas:
            velas.guardar(archivo_velas, guardadas)
    por_epoch = {f.epoch: f for f in cobros}
    cobros = [por_epoch[e] for e in sorted(por_epoch)]
    if cobros:
        guardar_funding(archivo_funding, cobros)
    return guardadas, cobros


def descargar(
    raiz: Path,
    simbolo: str,
    granularidad: int,
    desde: str,
    hoy: date | None = None,
    obtener: Obtener = obtener_http,
    pausa: float = 0.2,
    avisar: Callable[[str], None] = print,
) -> list[str]:
    """Baja los meses que falten de velas y funding y los une a lo guardado. Devuelve los fallos.

    Solo pide meses completos. Se detiene si fallan varios meses seguidos.
    """
    todos = meses(desde, hoy or date.today())
    archivo_velas = velas.ruta_historico(raiz, simbolo, granularidad)
    archivo_funding = ruta_funding(raiz, simbolo)
    guardadas = velas.cargar(archivo_velas) if archivo_velas.exists() else []
    cobros = cargar_funding(archivo_funding) if archivo_funding.exists() else []
    con_velas = {_mes_de(v.epoch) for v in guardadas}
    con_funding = {_mes_de(f.epoch) for f in cobros}
    fallos: list[str] = []
    nuevas: list[Vela] = []
    seguidos = 0
    for anio, mes in todos:
        pendientes = []
        if (anio, mes) not in con_velas:
            pendientes.append(("velas", url_velas(simbolo, granularidad, anio, mes)))
        if (anio, mes) not in con_funding:
            pendientes.append(("funding", url_funding(simbolo, anio, mes)))
        for tipo, url in pendientes:
            try:
                texto = bajar_mes(obtener, url)
                if texto is None:
                    raise ErrorBinance(f"Binance no tiene {url}.")
            except (ErrorBinance, OSError, zipfile.BadZipFile) as error:
                fallos.append(f"{anio}-{mes:02d} {tipo}: {error}")
                seguidos += 1
                if seguidos >= MAXIMO_FALLOS_SEGUIDOS:
                    fallos.append("Detenido: varios fallos seguidos. No conviene insistir.")
                    _guardar(archivo_velas, guardadas, nuevas, archivo_funding, cobros)
                    return fallos
                continue
            seguidos = 0
            if tipo == "velas":
                nuevas.extend(leer_velas(texto))
            else:
                cobros.extend(leer_funding(texto))
            avisar(f"{simbolo} {anio}-{mes:02d} {tipo}")
            time.sleep(pausa)
        if mes == 12:  # Guarda el avance cada año, por si se corta.
            guardadas, cobros = _guardar(archivo_velas, guardadas, nuevas, archivo_funding, cobros)
            nuevas = []
    guardadas, cobros = _guardar(archivo_velas, guardadas, nuevas, archivo_funding, cobros)
    faltan = huecos(guardadas, granularidad)
    avisar(
        f"{simbolo}: {len(guardadas)} velas de {granularidad}s, {len(cobros)} cobros de funding, "
        f"{len(faltan)} huecos"
    )
    return fallos
