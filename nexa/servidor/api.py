"""API local de Nexa: entrega velas, dibujos, fichas de riesgo y respuestas del chat a la app (zentora/), solo aquí."""

import json
import os
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import websockets

from nexa.analisis import dibujos
from nexa.chat import contexto, peticion, respuesta
from nexa.chat.cupo import Cupo
from nexa.chat.modelo import Ajustes, Chat, ErrorChat
from nexa.mercado.deriv import ErrorDeriv
from nexa.mercado.velas import Vela
from nexa.operar.seguridad import leer_env
from nexa.riesgo import ficha
from nexa.servidor.velas_vivo import TEMPORALIDADES, Velas

ERRORES_DERIV = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException)
LOCALES = ("127.0.0.1", "localhost")
DESCARTE_MAXIMO = 1_000_000  # Bytes que se leen como mucho de una petición.
ESTADO_CHAT = {
    "cupo": HTTPStatus.TOO_MANY_REQUESTS, "configuracion": HTTPStatus.SERVICE_UNAVAILABLE,
    "caidos": HTTPStatus.BAD_GATEWAY,
}


def crear(velas: Velas, puerto: int, config: dict | None = None, chat: Chat | None = None) -> ThreadingHTTPServer:
    class Peticion(BaseHTTPRequestHandler):
        def _anfitrion_valido(self) -> bool:
            # Evita que otra web llegue al servidor con un nombre que apunte a este equipo.
            return self.headers.get("Host", "").rsplit(":", 1)[0] in LOCALES

        def _cuerpo(self) -> bytes:
            # Se lee también si se va a rechazar: responder sin leerlo hace que Windows corte la conexión.
            try:
                longitud = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return b""
            return self.rfile.read(min(max(longitud, 0), DESCARTE_MAXIMO))

        def do_POST(self) -> None:
            self.close_connection = True
            contenido = self._cuerpo()
            if not self._anfitrion_valido():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            origen = urlsplit(self.headers.get("Origin", ""))  # Los navegadores lo mandan siempre en un POST.
            if origen.scheme != "http" or origen.hostname not in LOCALES:
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Origen no permitido."})
            if urlsplit(self.path).path != "/api/chat":
                return self._json(HTTPStatus.NOT_FOUND, {"error": "No existe."})
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Debe ser application/json."})
            try:
                longitud = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._json(HTTPStatus.LENGTH_REQUIRED, {"error": "Falta el tamaño de la petición."})
            if not 0 < longitud <= peticion.CUERPO_MAXIMO:
                return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "La petición es demasiado grande."})
            self._chat(contenido)

        def do_GET(self) -> None:
            if not self._anfitrion_valido():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            url = urlsplit(self.path)
            if url.path == "/api/opciones":
                return self._json(HTTPStatus.OK, {
                    "mercados": [
                        {"nombre": n, **{k: d[k] for k in ("decimales", "lote_minimo")}}
                        for n, d in (config or {}).get("mercados", {}).items()
                    ],
                    "temporalidades": list(TEMPORALIDADES),
                    "modelos_chat": list(chat.ajustes.modelos) if chat else [],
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
                "estructuras": dibujos.estructuras(cerradas(temporalidad), estrategia),
                "tendencia": [
                    dibujos.tendencia(cerradas(marco), marco, estrategia)
                    for marco in dibujos.TEMPORALIDADES_TENDENCIA
                ],
            }

        def _chat(self, cuerpo: bytes) -> None:
            if config is None:
                return self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Falta la configuración."})
            try:
                pregunta = peticion.leer(cuerpo, config["mercados"], TEMPORALIDADES)
            except ValueError as error:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            if chat is None:
                return self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "El chat no está disponible."})
            if pregunta.modelo is not None and pregunta.modelo not in chat.ajustes.modelos:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "Ese modelo no está entre los permitidos."})
            datos = ficha.datos_de(config, pregunta.mercado)
            try:
                recientes = velas.ultimas(pregunta.mercado, pregunta.temporalidad)
                if not recientes:
                    raise ErrorDeriv(f"{pregunta.mercado}: sin velas")
                analisis = self._dibujos(pregunta.mercado, pregunta.temporalidad)
                calculada = None
                if (o := pregunta.operacion) is not None:  # Sin saldo: la ficha del chat no sabe nada de la cuenta.
                    calculada = ficha.calcular(
                        config, pregunta.mercado, o["entrada"], o["stop"], o.get("objetivo"), o.get("lote"),
                        None, self._cambio(pregunta.mercado, datos["moneda"], o["entrada"]), None,
                    )
            except ValueError as error:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            except ERRORES_DERIV:
                return self._json(HTTPStatus.BAD_GATEWAY, {"error": "Deriv no responde."})
            texto, citables = contexto.datos(
                pregunta.mercado, pregunta.temporalidad, datos["decimales"], recientes[-1], analisis,
                pregunta.operacion, calculada, pregunta.dibujos, pregunta.pregunta, recientes,
            )
            try:
                contestada = chat.preguntar(
                    contexto.mensajes(pregunta.pregunta, pregunta.historial, texto), pregunta.modelo
                )
            except ErrorChat as error:
                return self._json(ESTADO_CHAT[error.codigo], {"error": str(error), "codigo": error.codigo})
            self._json(HTTPStatus.OK, {
                **respuesta.interpretar(contestada.texto, citables, datos["decimales"]),
                "proveedor": contestada.proveedor,
                "modelo": contestada.modelo,
                "de_reserva": contestada.de_reserva,
            })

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
            try:
                self.send_response(estado)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(cuerpo)
            except ConnectionError:  # El navegador dejó de esperar (cambió de mercado o recargó): no es un fallo.
                self.close_connection = True

        def log_message(self, *args) -> None:  # Sin una línea por petición en la terminal.
            pass

    return ThreadingHTTPServer(("127.0.0.1", puerto), Peticion)


def archivo_cupo() -> Path:
    """NEXA_CUPO desvía el contador (pruebas y revisiones), para no gastar el cupo apuntado de verdad."""
    return Path(os.environ.get("NEXA_CUPO") or Path("datos") / "chat" / "cupo.json")


def clave_de_env(nombre: str) -> str | None:
    """Las claves del chat salen solo de .env: una del sistema, quizá de pago, no se usa sin querer."""
    return leer_env(Path(".env"), (nombre,), entorno=False).get(nombre)


def servir(puerto: int, config: dict) -> None:
    simbolos = {nombre: datos["deriv"] for nombre, datos in config["mercados"].items()}
    try:
        ajustes = Ajustes.de(config)  # Un modelo de pago o un ajuste mal escrito impide arrancar.
    except ValueError as error:
        raise SystemExit(f"config.yaml: {error}") from None
    chat = Chat(
        ajustes,
        clave_de_env,  # Se lee en cada pregunta: poner una clave no exige reiniciar.
        Cupo(archivo_cupo()),
    )
    servidor = crear(Velas(simbolos), puerto, config, chat)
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
