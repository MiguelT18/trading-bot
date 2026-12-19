"""Métricas de 5m de futuros de Binance (E8.8): interés abierto, ratios de largos y cortos y volumen comprador."""

import csv
import zipfile
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import NamedTuple

from nexa.mercado.binance import ErrorBinance, Obtener, bajar_mes, obtener_http

BASE_DIARIA = "https://data.binance.vision/data/futures/um/daily"
PRIMER_DIA = "2020-09-01"  # Primer archivo de métricas de BTCUSDT en data.binance.vision.
MAXIMO_FALLOS_SEGUIDOS = 3


class Metrica(NamedTuple):
    epoch: int  # Momento de la medida, en segundos UTC. Una medida vacía en el archivo de Binance es None.
    interes: float | None  # Interés abierto, en BTC.
    interes_usd: float | None  # Interés abierto, en USDT.
    ratio_top_cuentas: float | None  # Largos / cortos entre las cuentas grandes (por número de cuentas).
    ratio_top_posiciones: float | None  # Largos / cortos entre las cuentas grandes (por tamaño de posición).
    ratio_cuentas: float | None  # Largos / cortos entre todas las cuentas.
    ratio_taker: float | None  # Volumen comprador / vendedor a mercado en esos 5 minutos.


def url_metricas(simbolo: str, dia: date) -> str:
    return f"{BASE_DIARIA}/metrics/{simbolo}/{simbolo}-metrics-{dia.isoformat()}.zip"


def ruta_metricas(raiz: Path, simbolo: str) -> Path:
    return raiz / "datos" / "historico" / f"{simbolo}_metricas.csv"


def dias(desde: str, hoy: date) -> list[date]:
    """Días completos desde `desde` hasta ayer."""
    actual, resultado = date.fromisoformat(desde), []
    while actual < hoy:
        resultado.append(actual)
        actual += timedelta(days=1)
    return resultado


def _numero(texto: str) -> float | None:
    try:
        return float(texto)
    except ValueError:
        return None


def leer_metricas(texto: str) -> list[Metrica]:
    """Columnas: create_time (texto UTC), symbol y las seis medidas.

    Binance deja vacías algunas medidas en ciertos periodos (los ratios de cuentas grandes en 2022): esas
    medidas quedan en None y la fila se conserva. Ignora las filas sin ninguna medida.
    """
    resultado = []
    for fila in csv.reader(texto.splitlines()):
        if not fila or not fila[0][:1].isdigit() or len(fila) < 8:
            continue
        valores = [_numero(x) for x in fila[2:8]]
        if all(v is None for v in valores):
            continue
        momento = datetime.fromisoformat(fila[0]).replace(tzinfo=UTC)
        resultado.append(Metrica(int(momento.timestamp()), *valores))
    return resultado


def unir(guardadas: list[Metrica], nuevas: list[Metrica]) -> list[Metrica]:
    por_epoch = {m.epoch: m for m in [*guardadas, *nuevas]}
    return [por_epoch[e] for e in sorted(por_epoch)]


def guardar(archivo: Path, lista: list[Metrica]) -> None:
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("w", newline="", encoding="utf-8") as salida:
        escritor = csv.writer(salida)
        escritor.writerow(Metrica._fields)
        escritor.writerows(lista)


def cargar(archivo: Path) -> list[Metrica]:
    with archivo.open(newline="", encoding="utf-8") as entrada:
        return [
            Metrica(int(f["epoch"]), *(_numero(f[c]) for c in Metrica._fields[1:])) for f in csv.DictReader(entrada)
        ]


def _bajar_dia(obtener: Obtener, simbolo: str, dia: date) -> tuple[date, list[Metrica] | None, str | None]:
    url = url_metricas(simbolo, dia)
    try:
        texto = bajar_mes(obtener, url)
        if texto is None:
            raise ErrorBinance(f"Binance no tiene {url}.")
        return dia, leer_metricas(texto), None
    except (ErrorBinance, OSError, zipfile.BadZipFile) as error:
        return dia, None, f"{dia}: {error}"


def descargar(
    raiz: Path,
    simbolo: str,
    desde: str = PRIMER_DIA,
    hoy: date | None = None,
    obtener: Obtener = obtener_http,
    hilos: int = 8,
    avisar: Callable[[str], None] = print,
    guardar_cada: int = 100,
) -> list[str]:
    """Baja los días que falten, varios a la vez, y los une a lo guardado. Devuelve los fallos.

    Un día que Binance no tiene se anota como fallo y se sigue; varios seguidos (en orden de fecha)
    detienen la descarga. Guarda el avance cada `guardar_cada` días.
    """
    archivo = ruta_metricas(raiz, simbolo)
    guardadas = cargar(archivo) if archivo.exists() else []
    con_datos = {datetime.fromtimestamp(m.epoch, UTC).date() for m in guardadas}
    pendientes = [d for d in dias(desde, hoy or date.today()) if d not in con_datos]
    fallos: list[str] = []
    seguidos = 0
    for inicio in range(0, len(pendientes), guardar_cada):
        bloque = pendientes[inicio : inicio + guardar_cada]
        with ThreadPoolExecutor(max_workers=hilos) as grupo:
            hechos = list(grupo.map(lambda d: _bajar_dia(obtener, simbolo, d), bloque))
        nuevas: list[Metrica] = []
        for dia, lista, fallo in hechos:  # En orden de fecha.
            if fallo:
                fallos.append(fallo)
                seguidos += 1
                if seguidos >= MAXIMO_FALLOS_SEGUIDOS:
                    fallos.append("Detenido: varios fallos seguidos. No conviene insistir.")
                    break
                continue
            seguidos = 0
            nuevas.extend(lista or [])
        guardadas = unir(guardadas, nuevas)
        if guardadas:
            guardar(archivo, guardadas)
        avisar(f"{simbolo} métricas hasta {bloque[-1]}")
        if fallos and fallos[-1].startswith("Detenido"):
            break
    avisar(f"{simbolo}: {len(guardadas)} métricas de 5m")
    return fallos
