"""Velas de 8 h de contado y perpetuo, y financiación de Binance, para E10.1: solo los meses pedidos."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from nexa.mercado import binance, velas
from nexa.mercado.binance import Obtener, obtener_http

CONTADO = "https://data.binance.vision/data/spot/monthly/klines"
INTENTOS = 3
TIPOS = ("contado", "perpetuo", "cobros")


def url(tipo: str, simbolo: str, anio: int, mes: int) -> str:
    if tipo == "cobros":
        return binance.url_funding(simbolo, anio, mes)
    base = CONTADO if tipo == "contado" else f"{binance.BASE}/klines"
    return f"{base}/{simbolo}/8h/{simbolo}-8h-{anio}-{mes:02d}.zip"


def ruta(raiz: Path, simbolo: str, tipo: str, prefijo: str = "financiacion") -> Path:
    return raiz / "datos" / "historico" / f"{prefijo}_{simbolo}_{tipo}.csv"


def periodo(desde: str, hasta: str) -> list[tuple[int, int]]:
    """Meses de `desde` a `hasta` («AAAA-MM»), ambos incluidos."""
    (a, m), (fin_a, fin_m) = (tuple(int(x) for x in str(t).split("-")) for t in (desde, hasta))
    return [(i // 12, i % 12 + 1) for i in range(a * 12 + m - 1, fin_a * 12 + fin_m)]


def _bajar(obtener: Obtener, direccion: str) -> str:
    """Un mes, con reintentos: la descarga vence a veces."""
    for intento in range(1, INTENTOS + 1):
        try:
            texto = binance.bajar_mes(obtener, direccion)
            if texto is None:
                raise binance.ErrorBinance(f"Binance no tiene {direccion}.")
            return texto
        except OSError:
            if intento == INTENTOS:
                raise
    raise AssertionError("sin intentos")


def descargar(
    raiz: Path,
    simbolos: list[str],
    desde: str,
    hasta: str,
    obtener: Obtener = obtener_http,
    avisar: Callable[[str], None] = print,
    hilos: int = 6,
    prefijo: str = "financiacion",
) -> list[str]:
    """Baja y guarda cada serie completa; si falta un mes, esa serie no se guarda. Devuelve los fallos."""
    fallos: list[str] = []
    meses = periodo(desde, hasta)
    with ThreadPoolExecutor(hilos) as grupo:
        for simbolo in simbolos:
            for tipo in TIPOS:
                direcciones = [url(tipo, simbolo, a, m) for a, m in meses]
                try:
                    textos = list(grupo.map(lambda d: _bajar(obtener, d), direcciones))
                except (binance.ErrorBinance, OSError, ValueError) as error:
                    fallos.append(f"{simbolo} {tipo}: {error}")
                    continue
                archivo = ruta(raiz, simbolo, tipo, prefijo)
                if tipo == "cobros":
                    cobros = [c for t in textos for c in binance.leer_funding(t)]
                    binance.guardar_funding(archivo, sorted(cobros))
                    avisar(f"{simbolo} {tipo}: {len(cobros)}")
                else:
                    lista = sorted(v for t in textos for v in binance.leer_velas(t))
                    velas.guardar(archivo, lista)
                    avisar(f"{simbolo} {tipo}: {len(lista)} velas, {len(binance.huecos(lista, 28800))} huecos")
    return fallos
