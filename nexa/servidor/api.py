"""API local de Nexa: entrega velas, dibujos y fichas de riesgo a la app (zentora/), solo en este equipo."""

import json
import time
from collections.abc import Callable
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import websockets

from nexa.analisis import dibujos
from nexa.mercado.deriv import ErrorDeriv
from nexa.mercado.velas import Vela
from nexa.riesgo import ficha
from nexa.servidor.velas_vivo import INDICES, TEMPORALIDADES, Velas


def crear(
    velas: Velas,
    puerto: int,
    config: dict | None = None,
    reloj: Callable[[], float] = time.time,
) -> ThreadingHTTPServer:
    class Peticion(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # Evita que otra web llegue al servidor con un nombre que apunte a este equipo.
            anfitrion = self.headers.get("Host", "").rsplit(":", 1)[0]
            if anfitrion not in ("127.0.0.1", "localhost"):
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            url = urlsplit(self.path)
            if url.path == "/api/opciones":
                return self._json(
                    HTTPStatus.OK,
                    {"indices": INDICES, "temporalidades": list(TEMPORALIDADES)},
                )
            if url.path in ("/api/velas", "/api/dibujos"):
                parametros = parse_qs(url.query)
                indice = parametros.get("indice", [""])[0]
                temporalidad = parametros.get("temporalidad", [""])[0]
                try:
                    if url.path == "/api/velas":
                        cuerpo = {"velas": velas.ultimas(indice, temporalidad)}
                    else:
                        cuerpo = self._dibujos(indice, temporalidad)
                except ValueError as error:
                    return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                except (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException):
                    return self._json(HTTPStatus.BAD_GATEWAY, {"error": "Deriv no responde."})
                return self._json(HTTPStatus.OK, cuerpo)
            if url.path == "/api/ficha":
                return self._ficha(parse_qs(url.query))
            return self._json(HTTPStatus.NOT_FOUND, {"error": "No existe."})

        def _dibujos(self, indice: str, temporalidad: str) -> dict:
            if config is None:
                raise ValueError("Falta la configuración.")
            ahora = reloj()

            def cerradas(marco: str) -> list[Vela]:
                lista = [
                    Vela(v["time"], v["open"], v["high"], v["low"], v["close"])
                    for v in velas.ultimas(indice, marco)
                ]
                return dibujos.cerradas(lista, TEMPORALIDADES[marco], ahora)

            estrategia = config["estrategia"]
            return {
                "dibujos": dibujos.dibujar(cerradas(temporalidad), TEMPORALIDADES[temporalidad], estrategia),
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
                datos = ficha.calcular(
                    config, parametros.get("indice", [""])[0], entrada, stop,
                    numero("objetivo"), numero("lote"), numero("saldo"),
                )
            except ValueError as error:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            self._json(HTTPStatus.OK, datos)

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
    servidor = crear(Velas(), puerto, config)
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
