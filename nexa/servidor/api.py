"""API local de Nexa: entrega velas, dibujos, fichas de riesgo y respuestas del chat a la app (zentora/), solo aquí."""

import json
import os
import time
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import websockets

from nexa.analisis import dibujos, planes
from nexa.chat import contexto, peticion, respuesta
from nexa.chat.cupo import Cupo
from nexa.chat.guardadas import Guardadas
from nexa.chat.modelo import Ajustes, Chat, ErrorChat
from nexa.cuenta.supabase import ErrorCuenta
from nexa.mercado import macro
from nexa.mercado.deriv import ErrorDeriv
from nexa.mercado.noticias import Noticias
from nexa.mercado.velas import Vela
from nexa.operar.seguridad import leer_env
from nexa.riesgo import ficha
from nexa.servidor import cuenta_api
from nexa.servidor.velas_vivo import TEMPORALIDADES, Velas, en_segundo_plano

ERRORES_DERIV = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException)
LOCALES = ("127.0.0.1", "localhost")
DESCARTE_MAXIMO = 1_000_000  # Bytes que se leen como mucho de una petición.
ESTADO_CHAT = {
    "cupo": HTTPStatus.TOO_MANY_REQUESTS, "configuracion": HTTPStatus.SERVICE_UNAVAILABLE,
    "caidos": HTTPStatus.BAD_GATEWAY,
}


def crear(
    velas: Velas, puerto: int, config: dict | None = None, chat: Chat | None = None,
    cuenta: cuenta_api.Cuenta | None = None, exigir_cuenta: bool = True,  # False solo en pruebas del chat.
    noticias: Noticias | None = None,  # Sin él no se pide nada fuera.
) -> ThreadingHTTPServer:
    contestadas = Guardadas()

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
            ruta = urlsplit(self.path).path
            if ruta not in ("/api/chat", "/api/solicitud") and ruta not in cuenta_api.RUTAS_POST:
                return self._json(HTTPStatus.NOT_FOUND, {"error": "No existe."})
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Debe ser application/json."})
            try:
                longitud = int(self.headers.get("Content-Length", ""))
            except ValueError:
                return self._json(HTTPStatus.LENGTH_REQUIRED, {"error": "Falta el tamaño de la petición."})
            if not 0 < longitud <= peticion.CUERPO_MAXIMO:
                return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "La petición es demasiado grande."})
            if ruta == "/api/chat":
                return self._chat(contenido)
            if ruta == "/api/solicitud":
                # El último tramo lo pone el proxy del alojamiento; sin él (en local) se puede inventar, porque Next no
                # lo añade si ya viene. El tope total no depende de esto. Comprobarlo al publicar (E7.43).
                reenviado = self.headers.get("X-Forwarded-For", "").split(",")[-1].strip()
                estado, respuesta_ = cuenta_api.apuntar(cuenta, contenido, reenviado or self.client_address[0])
                return self._json(HTTPStatus(estado), respuesta_)
            self._cuenta("POST", ruta, contenido)
            if ruta in ("/api/chats/borrar", "/api/registro/borrar") and cuenta is not None:
                try:
                    sesion = cuenta.sesiones.de(cuenta_api.identificador(self.headers.get("Cookie")))
                except ErrorCuenta:
                    return  # Ya se contestó; lo guardado en memoria caduca solo.
                if sesion is not None:
                    contestadas.olvidar(sesion.id)

        def do_GET(self) -> None:
            if not self._anfitrion_valido():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "Anfitrión no permitido."})
            url = urlsplit(self.path)
            if url.path in cuenta_api.RUTAS_GET:
                return self._cuenta("GET", url.path, b"")
            if url.path == "/api/opciones":
                return self._json(HTTPStatus.OK, {
                    "mercados": [
                        {"nombre": n, **{k: d[k] for k in ("decimales", "lote_minimo", "grupo") if k in d}}
                        for n, d in (config or {}).get("mercados", {}).items()
                    ],
                    "temporalidades": list(TEMPORALIDADES),
                    "modelos_chat": list(chat.ajustes.modelos) if chat else [],
                })
            if url.path == "/api/eventos":
                return self._json(HTTPStatus.OK, {"eventos": macro.proximos(macro.cargar(), time.time())})
            if url.path == "/api/noticias":
                mercado = parse_qs(url.query).get("mercado", [""])[0]
                if mercado not in (config or {}).get("mercados", {}):
                    return self._json(HTTPStatus.BAD_REQUEST, {"error": "Mercado desconocido."})
                return self._json(HTTPStatus.OK, {"noticias": noticias.de(mercado, 6) if noticias else []})
            if url.path == "/api/precios":
                pedidos = parse_qs(url.query).get("mercado")  # Los que se están viendo; sin ninguno, todos.
                if "vivo" in parse_qs(url.query):  # La lista está a la vista.
                    velas.interesa(pedidos or ())
                return self._json(HTTPStatus.OK, {"precios": velas.precios(pedidos)})
            if url.path in ("/api/velas", "/api/dibujos"):
                parametros = parse_qs(url.query)
                mercado = parametros.get("mercado", [""])[0]
                temporalidad = parametros.get("temporalidad", [""])[0]
                try:
                    if url.path == "/api/velas":
                        cuerpo = self._velas(mercado, temporalidad, parametros)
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

        def _velas(self, mercado: str, temporalidad: str, parametros: dict[str, list[str]]) -> dict:
            """Todas, o solo las de `desde` en adelante (`parcial`) si la app ya tiene las anteriores."""
            lista = velas.ultimas(mercado, temporalidad, precarga="precarga" in parametros)
            if "precarga" not in parametros:
                velas.interesa((mercado,))  # El mercado abierto: su precio, en vivo.
            try:
                desde = int(parametros.get("desde", [""])[0])
            except ValueError:
                return {"velas": lista}
            if not lista or lista[0]["time"] > desde:  # Faltan demasiadas: se manda entera.
                return {"velas": lista}
            return {"velas": [v for v in lista if v["time"] >= desde], "parcial": True}

        def _cuenta(self, metodo: str, ruta: str, cuerpo: bytes) -> None:
            estado, respuesta_, galleta = cuenta_api.atender(
                cuenta, metodo, ruta, cuerpo, self.headers.get("Cookie"), self._completar
            )
            self._json(estado, respuesta_, galleta)

        def _completar(self, datos: dict) -> dict:
            """Valida la operación que se va a guardar y le añade lo que se arriesgaba y lo que se veía."""
            if config is None:
                raise ErrorCuenta("Falta la configuración.", 503)
            operacion = cuenta_api.leer_nueva(datos, config, TEMPORALIDADES)
            mercado, entrada = operacion["mercado"], operacion["entrada"]
            try:
                moneda = ficha.datos_de(config, mercado)["moneda"]
                calculada = ficha.calcular(
                    config, mercado, entrada, operacion["stop"], operacion["objetivo"], operacion["lote"],
                    None, self._cambio(mercado, moneda, entrada), None,
                )
            except ValueError as error:
                raise ErrorCuenta(str(error), 400) from None
            except ERRORES_DERIV:
                raise ErrorCuenta("Deriv no responde.") from None
            try:
                analisis = self._dibujos(mercado, operacion["temporalidad"])
                visto = {
                    "tendencia": analisis["tendencia"],
                    "zonas": [d for d in analisis["dibujos"] if d["tipo"] == "zona"],
                }
            except (ValueError, *ERRORES_DERIV):
                visto = {}  # Lo que se veía es un extra: no impide guardar.
            return {**operacion, "lote": calculada["lote"], "perdida_usd": calculada["perdida"], "visto": visto}

        def _dibujos(self, mercado: str, temporalidad: str) -> dict:
            if config is None:
                raise ValueError("Falta la configuración.")

            def cerradas(marco: str) -> list[Vela]:
                lista = [
                    Vela(v["time"], v["open"], v["high"], v["low"], v["close"])
                    for v in velas.al_dia(mercado, marco)
                ]
                return dibujos.cerradas(lista)

            estrategia = config["estrategia"]
            velas.preparar(mercado, (temporalidad, *dibujos.TEMPORALIDADES_TENDENCIA))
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
            sesion = None
            if cuenta is None and exigir_cuenta:
                return self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "Las cuentas no están configuradas."})
            if cuenta is not None:  # Antes de preguntar: sin sesión no se gasta cupo.
                try:
                    sesion = cuenta.sesion(self.headers.get("Cookie"))
                except ErrorCuenta as error:
                    codigo = {"codigo": "sesion"} if error.estado == 401 else {}
                    return self._json(HTTPStatus(error.estado), {"error": str(error), **codigo})
            if chat is None:
                return self._json(HTTPStatus.SERVICE_UNAVAILABLE, {"error": "El chat no está disponible."})
            if pregunta.modelo is not None and pregunta.modelo not in chat.ajustes.modelos:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": "Ese modelo no está entre los permitidos."})
            datos = ficha.datos_de(config, pregunta.mercado)
            try:
                marcos = (pregunta.temporalidad, *dibujos.TEMPORALIDADES_TENDENCIA)
                velas.preparar(pregunta.mercado, marcos, actual=pregunta.temporalidad)  # Todo de una vez.
                recientes = velas.ultimas(pregunta.mercado, pregunta.temporalidad, edad=10)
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
            alternativas = None  # Solo se proponen si la pregunta busca una entrada.
            if planes.pide_entrada(pregunta.pregunta):
                alternativas = [p for p in planes.proponer(
                    analisis["dibujos"], recientes, analisis["tendencia"], pregunta.temporalidad, datos["spread"],
                    datos["decimales"],
                ) if p["perfil"] == pregunta.riesgo]
            clave = None
            if sesion is not None:  # Lo mismo, de la misma persona y sin vela nueva cerrada: ya está contestado.
                cerrada = recientes[-2 if len(recientes) > 1 else -1]["time"]
                clave = (sesion.id, cerrada, repr(pregunta))
                if previa := contestadas.leer(clave):
                    return self._json(HTTPStatus.OK, {**previa, "en_cache": True})
            texto, citables = contexto.datos(
                pregunta.mercado, pregunta.temporalidad, datos["decimales"], recientes[-1], analisis,
                pregunta.operacion, calculada, pregunta.dibujos, pregunta.pregunta, recientes,
                () if "grupo" in datos else macro.proximos(macro.cargar(), time.time()),  # Sintéticos: sin noticias.
                sintetico="grupo" in datos,
                titulares=noticias.de(pregunta.mercado, 3) if noticias else (),
                planes=alternativas,
                riesgo=pregunta.riesgo,
            )
            try:
                contestada = chat.preguntar(
                    contexto.mensajes(pregunta.pregunta, pregunta.historial, texto, pregunta.cita), pregunta.modelo
                )
            except ErrorChat as error:
                return self._json(ESTADO_CHAT[error.codigo], {"error": str(error), "codigo": error.codigo})
            salida = {
                **respuesta.interpretar(contestada.texto, citables, datos["decimales"]),
                "proveedor": contestada.proveedor,
                "modelo": contestada.modelo,
                "de_reserva": contestada.de_reserva,
                "planes": alternativas or [],
            }
            if sesion is not None:
                identificador = str(uuid.uuid4())
                cita = {"cita": pregunta.cita} if pregunta.cita else {}
                try:
                    cuenta.registro.guardar_chat(sesion, {
                        "id": identificador, "mercado": pregunta.mercado, "temporalidad": pregunta.temporalidad,
                        "pregunta": pregunta.pregunta, "respuesta": {"pasos": salida["pasos"], **cita},
                        "proveedor": contestada.proveedor, "modelo": contestada.modelo,
                        **({"conversacion": pregunta.conversacion} if pregunta.conversacion else {}),
                    })
                    salida["id"], salida["guardado"] = identificador, True
                    if salida["formato"] == "json":
                        contestadas.poner(clave, salida)
                except ErrorCuenta as error:  # La respuesta ya está pagada con cupo: se entrega igual.
                    print(f"Chat sin guardar. {error}", flush=True)
                    salida["guardado"] = False
            self._json(HTTPStatus.OK, salida)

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

        def _json(self, estado: HTTPStatus, cuerpo: dict, galleta: str | None = None) -> None:
            self._enviar(estado, "application/json; charset=utf-8", json.dumps(cuerpo).encode(), galleta)

        def _enviar(self, estado: HTTPStatus, tipo: str, cuerpo: bytes, galleta: str | None = None) -> None:
            try:
                self.send_response(estado)
                self.send_header("Content-Type", tipo)
                self.send_header("Content-Length", str(len(cuerpo)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                if galleta:
                    self.send_header("Set-Cookie", galleta)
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


def con_sinteticos(config: dict) -> dict:
    """La app trata igual los índices sintéticos; las descargas y el backtest solo leen `mercados`."""
    return {**config, "mercados": {**config["mercados"], **config.get("sinteticos", {})}}


def servir(puerto: int, config: dict) -> None:
    config = con_sinteticos(config)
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
    try:
        cuenta = cuenta_api.Cuenta.de_env()
    except ValueError as error:
        raise SystemExit(f".env: {error}") from None
    print("Cuentas activas: se pide iniciar sesión." if cuenta else
          "Sin cuentas: faltan SUPABASE_URL o SUPABASE_ANON_KEY en .env. La app no deja entrar y el chat no responde.", flush=True)
    velas = Velas(simbolos)
    velas.precios()  # Los de todos los mercados, ya: la lista sale llena.

    def vigilar_interes() -> None:  # Con la app cerrada nadie pregunta: se dejan los precios en vivo.
        while True:
            time.sleep(5)
            velas.caducar()

    en_segundo_plano(vigilar_interes)
    noticias = Noticias()
    for mercado in config["mercados"]:
        noticias.de(mercado)  # Se piden ya, por detrás: la primera pregunta no espera.
    servidor = crear(velas, puerto, config, chat, cuenta, noticias=noticias)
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
