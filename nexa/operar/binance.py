"""Testnet de Binance, contado y futuros USDⓈ-M, por su API REST oficial y firmada."""

import hashlib
import hmac
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from nexa.operar.seguridad import exigir_binance


class ErrorCuenta(Exception):
    """La cuenta rechazó o no respondió una petición. El texto no lleva claves ni firmas."""


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # Una redirección podría sacar la petición de la testnet.
        return None


def _enviar_http(peticion: urllib.request.Request) -> bytes:
    with urllib.request.build_opener(_SinRedireccion).open(peticion, timeout=20) as respuesta:
        return respuesta.read()


class Binance:
    """Lo común a contado y futuros: firma, reloj y reglas de cada símbolo."""

    tipo = ""

    def __init__(self, url: str, clave: str, secreto: str, simbolos: list[str], enviar=_enviar_http, reloj=time.time):
        self.url = exigir_binance(self.tipo, url)
        self.simbolos = list(simbolos)
        self._clave, self._secreto = clave, secreto.encode()
        self._http, self._reloj = enviar, reloj
        self._reglas: dict = {}

    def _pedir(self, metodo: str, ruta: str, parametros: dict | None = None, firmado: bool = True):
        parametros = dict(parametros or {})
        cabeceras = {}
        if firmado:
            parametros |= {"recvWindow": 10_000, "timestamp": int(self._reloj() * 1000)}
            cabeceras["X-MBX-APIKEY"] = self._clave
        consulta = urllib.parse.urlencode(parametros)
        if firmado:
            consulta += "&signature=" + hmac.new(self._secreto, consulta.encode(), hashlib.sha256).hexdigest()
        url = f"{self.url}{ruta}" + (f"?{consulta}" if consulta else "")
        peticion = urllib.request.Request(url, method=metodo, headers=cabeceras)
        try:
            return json.loads(self._http(peticion))
        except urllib.error.HTTPError as error:
            try:
                detalle = json.loads(error.read())
                texto = f"{detalle.get('code')}: {detalle.get('msg')}"
            except (ValueError, AttributeError):
                texto = f"HTTP {error.code}"
            raise ErrorCuenta(f"Binance {self.tipo} {ruta}: {texto}") from None
        except (OSError, ValueError) as error:
            raise ErrorCuenta(f"Binance {self.tipo} {ruta}: {type(error).__name__}") from None


class Contado(Binance):
    tipo = "contado"
    nombre = "contado"

    def precio(self, simbolo: str) -> float:
        return float(self._pedir("GET", "/api/v3/ticker/price", {"symbol": simbolo}, firmado=False)["price"])

    def _saldos(self) -> dict[str, float]:
        datos = self._pedir("GET", "/api/v3/account", {"omitZeroBalances": "true"})
        return {b["asset"]: float(b["free"]) + float(b["locked"]) for b in datos["balances"]}

    def posiciones(self) -> dict[str, float]:
        """Lo que hay de cada moneda de los símbolos vigilados (BTCUSDT → BTC)."""
        saldos = self._saldos()
        return {s: saldos.get(s.removesuffix("USDT"), 0.0) for s in self.simbolos}

    def saldo(self) -> float:
        """USDT más el valor de las monedas vigiladas. El resto de la testnet no cuenta."""
        saldos = self._saldos()
        monedas = ((s, saldos.get(s.removesuffix("USDT"), 0.0)) for s in self.simbolos)
        return saldos.get("USDT", 0.0) + sum(q * self.precio(s) for s, q in monedas if q)


class Futuros(Binance):
    tipo = "futuros"
    nombre = "futuros"

    def precio(self, simbolo: str) -> float:
        return float(self._pedir("GET", "/fapi/v1/ticker/price", {"symbol": simbolo}, firmado=False)["price"])

    def saldo(self) -> float:
        return float(self._pedir("GET", "/fapi/v3/account")["totalMarginBalance"])

    def posiciones(self) -> dict[str, float]:
        """Cantidad con signo de cada perpetuo abierto. Nexa solo entiende el modo de una dirección."""
        abiertas = {}
        for p in self._pedir("GET", "/fapi/v3/positionRisk"):
            cantidad = float(p["positionAmt"])
            if not cantidad:
                continue
            if p.get("positionSide", "BOTH") != "BOTH":
                raise ErrorCuenta("Binance futuros está en modo de cobertura: cámbialo a modo de una dirección.")
            abiertas[p["symbol"]] = cantidad
        return abiertas
