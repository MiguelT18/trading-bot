"""API local de Nexa: entrega velas, dibujos y fichas de riesgo a la app (zentora/), solo en este equipo."""

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import websockets

from nexa.analisis import dibujos
from nexa.mercado.deriv import ErrorDeriv
from nexa.mercado.velas import Vela
from nexa.riesgo import ficha
from nexa.servidor.velas_vivo import TEMPORALIDADES, Velas

ERRORES_DERIV = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException)


def crear(velas: Velas, puerto: int, config: dict | None = None) -> ThreadingHTTPServer:
    class Peticion(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # Evita que otra web llegue al servidor con un nombre que apunte a este equipo.
            anfitrion = self.headers.get("Host", "").rsplit(":", 1)[0]
            if anfitrion not in ("127.0.0.1", "localhost"):
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            url = urlsplit(self.path)
            if url.path == "/api/opciones":
                return self._json(HTTPStatus.OK, {
                    "mercados": [
                        {"nombre": n, **{k: d[k] for k in ("decimales", "lote_minimo")}}
                        for n, d in (config or {}).get("mercados", {}).items()
                    ],
                    "temporalidades": list(TEMPORALIDADES),
                })
            if url.path in ("/api/velas", "/api/dibujos"):
                parametros = parse_qs(url.query)
                mercado = parametros.get("mercado", [""])[0]
                temporalidad = parametros.get("temporalidad", [""])[0]
                try:
                    if url.path == "/api/velas":
                        cuerpo = {"velas": velas.ultimas(mercado, temporalidad)}
                    else:
                        cuerpo = self._dibujos(mercado, temporalidad)
                except ValueError as error:
                    return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                except ERRORES_DERIV:
                    return self._json(HTTPStatus.BAD_GATEWAY, {"error": "Deriv no responde."})
                return self._json(HTTPStatus.OK, cuerpo)
            if url.path == "/api/ficha":
                return self._ficha(parse_qs(url.query))
            return self._json(HTTPStatus.NOT_FOUND, {"error": "No existe."})

        def _dibujos(self, mercado: str, temporalidad: str) -> dict:
            if config is None:
                raise ValueError("Falta la configuración.")

            def cerradas(marco: str) -> list[Vela]:
                lista = [
                    Vela(v["time"], v["open"], v["high"], v["low"], v["close"])
                    for v in velas.ultimas(mercado, marco)
                ]
                return dibujos.cerradas(lista)

            estrategia = config["estrategia"]
            return {
                "dibujos": dibujos.dibujar(cerradas(temporalidad), estrategia),
                "tendencia": [
                    dibujos.tendencia(cerradas(marco), marco, estrategia)
                    for marco in dibujos.TEMPORALIDADES_TENDENCIA
                ],
            }

        def _ficha(self, parametros: dict[str, list[str]]) -> None:
            def numero(nombre: str) -> float | None:
                texto = parametros.get(nombre, [""])[0]
                try:
                    return float(texto) if texto else None
                except ValueError:
                    raise ValueError(f"El campo «{nombre}» no es un número.") from None

            try:
                entrada, stop = numero("entrada"), numero("stop")
                if config is None or entrada is None or stop is None:
                    raise ValueError("Faltan la entrada o el stop.")
                mercado = parametros.get("mercado", [""])[0]
                moneda = ficha.datos_de(config, mercado)["moneda"]
                datos = ficha.calcular(
                    config, mercado, entrada, stop,
                    numero("objetivo"), numero("lote"), numero("saldo"),
                    self._cambio(mercado, moneda, entrada),
                    numero("riesgo"),
                )
            except ValueError as error:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            except ERRORES_DERIV:
                return self._json(HTTPStatus.BAD_GATEWAY, {"error": "Deriv no responde."})
            self._json(HTTPStatus.OK, datos)

        def _cambio(self, mercado: str, moneda: str, entrada: float) -> float:
            """USD por unidad de `moneda`, con el último precio diario."""
            if moneda == "USD":
                return 1.0
            if mercado == "USDJPY":
                return 1 / entrada if entrada > 0 else 1.0  # La ficha rechaza las entradas no válidas.
            par = {"JPY": "USDJPY", "EUR": "EURUSD"}[moneda]
            lista = velas.ultimas(par, "1D")
            if not lista:
                raise ErrorDeriv(f"{par}: sin precio")
            precio = lista[-1]["close"]
            return 1 / precio if moneda == "JPY" else precio

        def _json(self, estado: HTTPStatus, cuerpo: dict) -> None:
            self._enviar(estado, "application/json; charset=utf-8", json.dumps(cuerpo).encode())

        def _enviar(self, estado: HTTPStatus, tipo: str, cuerpo: bytes) -> None:
            self.send_response(estado)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(cuerpo)

        def log_message(self, *args) -> None:  # Sin una línea por petición en la terminal.
            pass

    return ThreadingHTTPServer(("127.0.0.1", puerto), Peticion)


def servir(puerto: int, config: dict) -> None:
    simbolos = {nombre: datos["deriv"] for nombre, datos in config["mercados"].items()}
    servidor = crear(Velas(simbolos), puerto, config)
    print(
        f"API de Nexa en http://127.0.0.1:{servidor.server_address[1]}/api (Ctrl+C para cerrar)",
        flush=True,
    )
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
