"""Testnet de Binance, contado y futuros USDⓈ-M, por su API REST oficial y firmada."""

import hashlib
import hmac
import http.client
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request

from nexa.operar.ordenes import Abierta, Ejecucion, ErrorCuenta
from nexa.operar.seguridad import exigir_binance

INTENTOS = 5  # Consultas a una orden recién enviada.


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # Una redirección podría llevar la petición y las claves a otro equipo.
        return None


def enviar_sin_redireccion(peticion: urllib.request.Request) -> bytes:
    with urllib.request.build_opener(_SinRedireccion).open(peticion, timeout=20) as respuesta:
        return respuesta.read()


class Binance:
    """Lo común a contado y futuros: firma, reloj y reglas de cada símbolo."""

    tipo = ""
    _dormir = staticmethod(time.sleep)

    def __init__(self, url: str, clave: str, secreto: str, simbolos: list[str], enviar=enviar_sin_redireccion, reloj=time.time):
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
        except (OSError, ValueError, http.client.HTTPException) as error:  # Incluye respuestas cortadas.
            raise ErrorCuenta(f"Binance {self.tipo} {ruta}: {type(error).__name__}") from None

    def reglas(self, simbolo: str) -> dict:
        """Paso y mínimo de cantidad, mínimo en USDT y paso de precio del símbolo."""
        if simbolo not in self._reglas:
            filtros = {f["filterType"]: f for f in self._filtros(simbolo)}
            lote = filtros["LOT_SIZE"]
            nominal = filtros.get("NOTIONAL") or filtros.get("MIN_NOTIONAL") or {}
            self._reglas[simbolo] = {
                "paso": float(lote["stepSize"]), "minimo": float(lote["minQty"]),
                "nominal": float(nominal.get("minNotional") or nominal.get("notional") or 0),
                "tic": float(filtros["PRICE_FILTER"]["tickSize"]),
                # Máximo de una orden a mercado; 0 o ausente: sin tope conocido.
                "maximo": float(filtros.get("MARKET_LOT_SIZE", {}).get("maxQty") or 0),
            }
        return self._reglas[simbolo]

    def redondear(self, simbolo: str, cantidad: float, precio: float | None = None) -> float:
        """Hacia abajo al paso del símbolo; 0 si no llega al mínimo."""
        reglas = self.reglas(simbolo)
        cantidad = min(cantidad, reglas["maximo"] or cantidad)
        valor = round(math.floor(cantidad / reglas["paso"] + 1e-9) * reglas["paso"], 8)
        if valor < reglas["minimo"] or (precio is not None and valor * precio < reglas["nominal"]):
            return 0.0
        return valor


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

    def _filtros(self, simbolo: str) -> list[dict]:
        return self._pedir("GET", "/api/v3/exchangeInfo", {"symbol": simbolo}, firmado=False)["symbols"][0]["filters"]

    def enviar(self, simbolo: str, lado: str, cantidad: float, id_cliente: str, reducir: bool = False) -> Ejecucion:
        datos = self._pedir("POST", "/api/v3/order", {
            "symbol": simbolo, "side": lado, "type": "MARKET", "quantity": _texto(cantidad),
            "newClientOrderId": id_cliente, "newOrderRespType": "FULL",
        })
        hecho = float(datos["executedQty"])
        comisiones: dict[str, float] = {}
        for parte in datos.get("fills", []):
            moneda = parte["commissionAsset"]
            comisiones[moneda] = comisiones.get(moneda, 0.0) + float(parte["commission"])
        precio = float(datos["cummulativeQuoteQty"]) / hecho if hecho else 0.0
        return Ejecucion(str(datos["orderId"]), hecho, precio, comisiones)

    def abiertas(self) -> list[Abierta]:
        datos = [o for s in self.simbolos for o in self._pedir("GET", "/api/v3/openOrders", {"symbol": s})]
        return _ordenes(datos, lambda o: Abierta(
            str(o["orderId"]), o["symbol"], o["side"], float(o["origQty"]), "STOP" in o["type"]))

    def cancelar(self, orden: Abierta) -> None:
        self._pedir("DELETE", "/api/v3/order", {"symbol": orden.simbolo, "orderId": orden.id})

    def cancelar_todo(self) -> None:
        for simbolo in {o.simbolo for o in self.abiertas()}:  # Sin órdenes, Binance responde con error.
            self._pedir("DELETE", "/api/v3/openOrders", {"symbol": simbolo})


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

    def _filtros(self, simbolo: str) -> list[dict]:
        datos = self._pedir("GET", "/fapi/v1/exchangeInfo", firmado=False)
        return next(s for s in datos["symbols"] if s["symbol"] == simbolo)["filters"]

    def enviar(self, simbolo: str, lado: str, cantidad: float, id_cliente: str, reducir: bool = False) -> Ejecucion:
        parametros = {"symbol": simbolo, "side": lado, "type": "MARKET", "quantity": _texto(cantidad),
                      "newClientOrderId": id_cliente, "newOrderRespType": "RESULT"}
        if reducir:
            parametros["reduceOnly"] = "true"
        datos = self._pedir("POST", "/fapi/v1/order", parametros)
        if not _terminada(datos):  # Demo no siempre devuelve el resultado junto con la orden.
            datos = self._consultar(simbolo, id_cliente)
        comisiones: dict[str, float] = {}
        try:  # La orden ya está hecha: si no se leen las comisiones, no es un fallo de la orden.
            for parte in self._pedir("GET", "/fapi/v1/userTrades", {"symbol": simbolo, "orderId": datos["orderId"]}):
                moneda = parte["commissionAsset"]
                comisiones[moneda] = comisiones.get(moneda, 0.0) + float(parte["commission"])
        except (ErrorCuenta, KeyError, TypeError, ValueError):
            comisiones = {}
        return Ejecucion(str(datos["orderId"]), float(datos["executedQty"]), float(datos["avgPrice"]), comisiones)

    def _consultar(self, simbolo: str, id_cliente: str) -> dict:
        """La orden recién enviada, esperando unos segundos a que termine."""
        datos, fallo = None, None
        for _ in range(INTENTOS):
            try:
                datos = self._pedir("GET", "/fapi/v1/order", {"symbol": simbolo, "origClientOrderId": id_cliente})
            except ErrorCuenta as error:  # Recién creada puede no aparecer todavía.
                fallo = error
            if _terminada(datos):
                return datos
            self._dormir(1)
        if isinstance(datos, dict) and {"orderId", "executedQty", "avgPrice"} <= datos.keys():
            return datos  # Sigue sin terminar: se devuelve lo ejecutado hasta ahora.
        raise fallo or ErrorCuenta(f"Binance futuros: orden {id_cliente} enviada, pero sin resultado legible.")

    def cobros(self, desde_ms: int) -> list[dict]:
        """Financiación cobrada (positiva) o pagada desde `desde_ms`."""
        datos = self._pedir("GET", "/fapi/v1/income", {"incomeType": "FUNDING_FEE", "startTime": desde_ms,
                                                       "limit": 1000})
        return [{"momento": int(d["time"]), "simbolo": d["symbol"], "importe": float(d["income"])} for d in datos]

    def stop(self, simbolo: str, lado: str, cantidad: float, precio: float, id_cliente: str) -> str:
        """Stop a mercado que solo reduce. Binance los lleva como órdenes condicionales («algo»)."""
        tic = self.reglas(simbolo)["tic"]
        datos = self._pedir("POST", "/fapi/v1/algoOrder", {
            "algoType": "CONDITIONAL", "symbol": simbolo, "side": lado, "type": "STOP_MARKET",
            "quantity": _texto(cantidad), "triggerPrice": _texto(round(round(precio / tic) * tic, 8)),
            "reduceOnly": "true", "clientAlgoId": id_cliente,
        })
        return str(datos["algoId"])

    def abiertas(self) -> list[Abierta]:
        return self._normales() + self._stops()

    def _normales(self) -> list[Abierta]:
        return _ordenes(self._pedir("GET", "/fapi/v1/openOrders"), lambda o: Abierta(
            str(o["orderId"]), o["symbol"], o["side"], float(o["origQty"]), False))

    def _stops(self) -> list[Abierta]:
        # La forma de la respuesta de las condicionales está sin comprobar contra la testnet (supuesto).
        return _ordenes(self._pedir("GET", "/fapi/v1/openAlgoOrders"), lambda o: Abierta(
            str(o["algoId"]), o["symbol"], o["side"], float(o.get("quantity") or 0), True))

    def cancelar(self, orden: Abierta) -> None:
        if orden.es_stop:
            self._pedir("DELETE", "/fapi/v1/algoOrder", {"algoId": orden.id})
        else:
            self._pedir("DELETE", "/fapi/v1/order", {"symbol": orden.simbolo, "orderId": orden.id})

    def cancelar_todo(self) -> None:
        for leer in (self._normales, self._stops):  # Si fallan las condicionales, las normales ya están canceladas.
            for orden in leer():
                self.cancelar(orden)


def _terminada(datos) -> bool:
    return (isinstance(datos, dict) and {"orderId", "executedQty", "avgPrice"} <= datos.keys()
            and datos.get("status") in ("FILLED", "CANCELED", "EXPIRED", "REJECTED"))


def _ordenes(datos, convertir) -> list[Abierta]:
    try:
        return [convertir(o) for o in datos]
    except (TypeError, KeyError, ValueError, AttributeError):
        raise ErrorCuenta("Binance devolvió las órdenes abiertas con una forma inesperada.") from None


def _texto(numero: float) -> str:
    """Sin notación científica, que Binance no admite."""
    return f"{numero:.8f}".rstrip("0").rstrip(".")
