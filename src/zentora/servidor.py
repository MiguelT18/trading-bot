"""Servidor local del gráfico: entrega la página y las velas, solo en este equipo."""

import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import websockets

from src.api.deriv import ErrorDeriv
from src.zentora.velas_vivo import INDICES, TEMPORALIDADES, Velas

WEB = Path(__file__).parent / "web"
# Lista cerrada: nunca se construye una ruta de archivo con lo que pide el navegador.
ARCHIVOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/estilo.css": ("estilo.css", "text/css; charset=utf-8"),
}


def crear(velas: Velas, puerto: int) -> ThreadingHTTPServer:
    class Peticion(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            # Evita que otra web llegue al servidor con un nombre que apunte a este equipo.
            anfitrion = self.headers.get("Host", "").rsplit(":", 1)[0]
            if anfitrion not in ("127.0.0.1", "localhost"):
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            url = urlsplit(self.path)
            if url.path in ARCHIVOS:
                nombre, tipo = ARCHIVOS[url.path]
                return self._enviar(HTTPStatus.OK, tipo, (WEB / nombre).read_bytes())
            if url.path == "/api/opciones":
                return self._json(
                    HTTPStatus.OK,
                    {"indices": INDICES, "temporalidades": list(TEMPORALIDADES)},
                )
            if url.path == "/api/velas":
                parametros = parse_qs(url.query)
                try:
                    datos = velas.ultimas(
                        parametros.get("indice", [""])[0], parametros.get("temporalidad", [""])[0]
                    )
                except ValueError as error:
                    return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
                except (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException):
                    return self._json(HTTPStatus.BAD_GATEWAY, {"error": "Deriv no responde."})
                return self._json(HTTPStatus.OK, {"velas": datos})
            return self._json(HTTPStatus.NOT_FOUND, {"error": "No existe."})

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


def servir(puerto: int, abrir: bool = True) -> None:
    servidor = crear(Velas(), puerto)
    direccion = f"http://127.0.0.1:{servidor.server_address[1]}/"
    print(f"Zentora en {direccion} (Ctrl+C para cerrar)", flush=True)
    if abrir:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()
