"""Titulares recientes por mercado, de canales RSS públicos, con su fuente y su enlace (fundamental, fase 2)."""

import re
import threading
import time
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC
from email.utils import parsedate_to_datetime
from html import unescape
from http.client import HTTPException

CADUCIDAD = 600  # Segundos que vale un canal antes de volver a pedirlo.
REINTENTO = 60  # Tras un fallo.
ANTIGUEDAD_MAXIMA = 72 * 3600  # Más viejo ya no es «reciente».
MAXIMO = 5  # Titulares por mercado.
GENERALES = 2  # De ellos, los que no lo nombran pero hablan de la Fed.
BYTES_MAXIMOS = 2_000_000
TITULO_MAXIMO = 200


@dataclass(frozen=True)
class Canal:
    fuente: str
    url: str


FXSTREET = Canal("FXStreet", "https://www.fxstreet.es/rss/news")
COINTELEGRAPH = Canal("Cointelegraph", "https://cointelegraph.es/rss")
FED = Canal("Reserva Federal (en inglés)", "https://www.federalreserve.gov/feeds/press_monetary.xml")

# De cada mercado: sus canales y las palabras que lo nombran. Se comparan sin tildes ni mayúsculas.
_DOLAR = ("fed", "fomc", "reserva federal")  # Toca a todo lo que se mide en dólares, pero no nombra ningún mercado.
_BOLSA_EEUU = ("wall street", "s&p", "sp 500", "nasdaq", "dow jones", "nvidia")
MERCADOS: dict[str, tuple[tuple[Canal, ...], tuple[str, ...]]] = {
    "BTCUSD": ((COINTELEGRAPH, FED), ("bitcoin", "btc", "cripto", "criptomonedas")),
    "ETHUSD": ((COINTELEGRAPH, FED), ("ethereum", "eth", "ether", "cripto", "criptomonedas")),
    "XAUUSD": ((FXSTREET, FED), ("oro", "xau", "xau/usd")),
    "XAGUSD": ((FXSTREET, FED), ("plata", "xag", "xag/usd")),
    "EURUSD": ((FXSTREET, FED), ("euro", "eur/usd", "bce", "eurozona")),
    "USDJPY": ((FXSTREET, FED), ("yen", "usd/jpy", "boj", "banco de japon")),
    "GBPUSD": ((FXSTREET, FED), ("libra", "gbp/usd", "banco de inglaterra", "boe")),
    "AUDUSD": ((FXSTREET, FED), ("dolar australiano", "aud/usd", "rba")),
    "US SP 500": ((FXSTREET, FED), _BOLSA_EEUU),
    "US Tech 100": ((FXSTREET, FED), _BOLSA_EEUU),
    "Germany 40": ((FXSTREET,), ("dax", "alemania", "aleman", "bce", "bolsas europeas")),
    "Japan 225": ((FXSTREET,), ("nikkei", "japon", "boj", "banco de japon", "bolsas asiaticas")),
}


def _llano(texto: str) -> str:
    sin_tildes = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in sin_tildes if not unicodedata.combining(c))


def leer(crudo: bytes, canal: Canal) -> list[dict]:
    """Los titulares de un canal RSS. Solo enlaces https y texto sin etiquetas."""
    if b"<!DOCTYPE" in crudo or b"<!ENTITY" in crudo:  # Un canal no los necesita y sirven para atacar al lector.
        raise ValueError("Canal no admitido.")
    titulares = []
    for item in ET.fromstring(crudo).findall("./channel/item"):
        titulo = " ".join(re.sub(r"<[^>]*>", " ", unescape(item.findtext("title") or "")).split())
        enlace = (item.findtext("link") or "").strip()
        try:
            fecha = parsedate_to_datetime(item.findtext("pubDate") or "")
        except (ValueError, TypeError):
            continue
        if not titulo or not enlace.startswith("https://"):
            continue
        fecha = fecha if fecha.tzinfo else fecha.replace(tzinfo=UTC)
        titulares.append({
            "titulo": titulo[:TITULO_MAXIMO], "fuente": canal.fuente, "enlace": enlace,
            "hora": int(fecha.timestamp()),
        })
    return titulares


def pedir(url: str) -> bytes:
    peticion = urllib.request.Request(url, headers={"User-Agent": "Zentora (lector de noticias)"})
    with urllib.request.urlopen(peticion, timeout=8) as respuesta:
        return respuesta.read(BYTES_MAXIMOS)


def _patron(palabras: tuple[str, ...]) -> re.Pattern:
    """Palabras enteras: «oro» no está en «tesoro»."""
    return re.compile("|".join(rf"(?<![a-z0-9]){re.escape(p)}(?![a-z0-9])" for p in palabras))


class Noticias:
    """Guarda cada canal y lo renueva por detrás: quien pregunta no espera a la red si ya hay algo."""

    def __init__(self, traer: Callable[[str], bytes] = pedir, reloj: Callable[[], float] = time.time):
        self._traer, self._reloj = traer, reloj
        self._cerrojo = threading.Lock()
        self._guardado: dict[Canal, list[dict]] = {}
        self._proxima: dict[Canal, float] = {}
        self._pidiendo: dict[Canal, threading.Thread] = {}

    def _renovar(self, canal: Canal) -> None:
        try:
            titulares = leer(self._traer(canal.url), canal)
        except (OSError, ValueError, HTTPException, ET.ParseError):
            titulares = None  # Se conserva lo anterior.
        with self._cerrojo:
            if titulares is not None:
                self._guardado[canal] = titulares
            self._proxima[canal] = self._reloj() + (REINTENTO if titulares is None else CADUCIDAD)
            self._pidiendo.pop(canal, None)

    def _lanzar(self, canal: Canal) -> threading.Thread | None:
        with self._cerrojo:
            if canal not in self._pidiendo and self._reloj() >= self._proxima.get(canal, 0):
                hilo = threading.Thread(target=self._renovar, args=(canal,), daemon=True)
                self._pidiendo[canal] = hilo
                hilo.start()
            return self._pidiendo.get(canal)

    def de(self, mercado: str, espera: float = 0) -> list[dict]:
        """Los titulares del mercado, del más reciente al más antiguo. `espera` solo cuenta si aún no hay nada."""
        if mercado not in MERCADOS:
            return []
        canales, palabras = MERCADOS[mercado]
        limite = time.monotonic() + espera
        for canal, hilo in [(c, self._lanzar(c)) for c in canales]:
            if hilo is not None and canal not in self._guardado:
                hilo.join(max(0, limite - time.monotonic()))
        propio, dolar = _patron(palabras), _patron(_DOLAR)
        desde = self._reloj() - ANTIGUEDAD_MAXIMA
        with self._cerrojo:
            titulares = [t for canal in canales for t in self._guardado.get(canal, ())]
        recientes = sorted((t for t in titulares if t["hora"] >= desde), key=lambda t: t["hora"], reverse=True)
        propios = [t for t in recientes if propio.search(_llano(t["titulo"]))][:MAXIMO]
        # Lo de la Fed rellena lo que quede; su canal oficial habla de tipos aunque el titular no la nombre.
        generales = [
            t for t in recientes
            if t not in propios and FED in canales and (t["fuente"] == FED.fuente or dolar.search(_llano(t["titulo"])))
        ][:min(GENERALES, MAXIMO - len(propios))]
        return sorted(propios + generales, key=lambda t: t["hora"], reverse=True)
