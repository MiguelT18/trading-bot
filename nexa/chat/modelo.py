"""Conexión con el modelo de lenguaje del chat: tres proveedores gratuitos, en orden y con cupo propio (DEC-067)."""

import json
import math
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from http.client import HTTPException
from zoneinfo import ZoneInfo

from nexa.chat.cupo import VENTANA, Cupo

MAXIMO_MODELOS_OPENROUTER = 3  # OpenRouter no admite más en la lista de reservas.
MAXIMO_RESPUESTA = 1_000_000  # Bytes que se leen de una respuesta.
MAXIMA_PAUSA = 86_400  # Segundos; tope de lo que se obedece de Retry-After.


@dataclass(frozen=True)
class Servicio:
    titulo: str
    url: str  # Fija en el código: una dirección cambiada en config.yaml se llevaría la clave.
    clave: str  # Nombre de la variable en .env.
    modelos: frozenset[str] | None  # Lista cerrada; None: solo los que acaben en «:free».

    def permite(self, modelo) -> bool:
        if not isinstance(modelo, str):
            return False
        if self.modelos is None:
            return modelo.endswith(":free") and modelo != ":free"
        return modelo in self.modelos


# Solo modelos con nivel gratuito, comprobados el 2026-12-22 en la documentación de cada proveedor.
SERVICIOS = {
    "gemini": Servicio(
        "Gemini", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY",
        frozenset({"gemini-3.6-flash", "gemini-3.8-flash"}),
    ),
    "openrouter": Servicio("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", "OPENROUTER_API_KEY", None),
    "groq": Servicio(
        "Groq", "https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY",
        frozenset({"openai/gpt-oss-120b"}),
    ),
}

MOTIVOS = {
    "sin_clave": "falta la clave ({clave} en .env)",
    "clave_rechazada": "no acepta la clave ({clave})",
    "pago": "pide crédito (la facturación debe estar desactivada)",
    "cupo_minuto": "demasiadas preguntas seguidas",
    "cupo_dia": "cupo gratuito de hoy agotado",
    "pausa": "en pausa unos minutos tras llegar a su límite",
    "cupo_remoto": "llegó a su límite gratuito",
    "caidos": "no responde o está saturado",
    "sin_conexion": "sin conexión",
    "tiempo": "tardó demasiado",
    "sin_tiempo": "no quedó tiempo para preguntarle",
}
_DE_CUPO = {"cupo_minuto", "cupo_dia", "pausa", "cupo_remoto"}
_DE_AJUSTES = {"sin_clave", "clave_rechazada", "pago"}


class ErrorChat(Exception):
    """Nadie pudo contestar. El mensaje se arma con textos fijos: nunca la clave ni lo que dijo un servidor."""

    def __init__(self, fallos: list[tuple[str, str]]):
        self.fallos = fallos  # (nombre del proveedor, motivo), en el orden en que se probaron.
        motivos = {motivo for _, motivo in fallos}
        if motivos <= _DE_AJUSTES:  # Algo que arreglar: se dice qué, proveedor por proveedor.
            self.codigo = "configuracion"
            detalle = "; ".join(
                f"{SERVICIOS[n].titulo}: {MOTIVOS[m].format(clave=SERVICIOS[n].clave)}" for n, m in fallos
            )
            super().__init__(f"Nexa no pudo contestar. {detalle}. El resto de Zentora sigue funcionando.")
        elif motivos & _DE_CUPO:  # Con uno sin cupo basta: al trader solo le toca esperar.
            self.codigo = "cupo"
            super().__init__("Nexa se quedó sin cupo gratuito. Prueba más tarde.")
        else:
            self.codigo = "caidos"
            super().__init__("Nexa no está disponible ahora. Prueba más tarde.")


@dataclass(frozen=True)
class Respuesta:
    texto: str
    proveedor: str  # Nombre para mostrar.
    modelo: str  # El que contestó, según el proveedor.
    de_reserva: bool  # No fue el primero al que se preguntó.


@dataclass(frozen=True)
class Proveedor:
    nombre: str
    modelos: tuple[str, ...]
    espera_s: float
    max_tokens: int
    limite_minuto: int
    limite_dia: int
    reinicio: str  # Zona horaria en cuya medianoche se renueva el cupo, o «24h».
    razonamiento: str | None = None  # reasoning_effort, donde se admite.


def _positivo(datos: dict, campo: str, donde: str) -> float:
    valor = datos.get(campo)
    if isinstance(valor, bool) or not isinstance(valor, int | float) or not math.isfinite(valor) or valor <= 0:
        raise ValueError(f"{donde}: «{campo}» debe ser un número mayor que 0.")
    return valor


def _proveedor(datos) -> Proveedor:
    nombre = datos.get("nombre") if isinstance(datos, dict) else None
    servicio = SERVICIOS.get(nombre) if isinstance(nombre, str) else None
    if servicio is None:
        raise ValueError(f"chat: proveedor «{nombre}» desconocido (valen: {', '.join(SERVICIOS)}).")
    donde = f"chat.{nombre}"
    modelos = datos.get("modelos")
    if not isinstance(modelos, list) or not modelos:
        raise ValueError(f"{donde}: faltan los «modelos».")
    for modelo in modelos:
        if not servicio.permite(modelo):
            raise ValueError(f"{donde}: «{modelo}» no está en la lista de modelos gratuitos permitidos.")
    if len(set(modelos)) != len(modelos):
        raise ValueError(f"{donde}: hay un modelo repetido.")
    if nombre == "openrouter" and len(modelos) > MAXIMO_MODELOS_OPENROUTER:
        raise ValueError(f"{donde}: como mucho {MAXIMO_MODELOS_OPENROUTER} modelos.")
    reinicio = datos.get("reinicio")
    if reinicio != VENTANA:
        try:
            ZoneInfo(reinicio)
        except (KeyError, ValueError, TypeError, OSError):
            raise ValueError(f"{donde}: «reinicio» debe ser una zona horaria o «{VENTANA}».") from None
    razonamiento = datos.get("razonamiento")
    if razonamiento not in (None, "low", "medium", "high"):
        raise ValueError(f"{donde}: «razonamiento» debe ser low, medium o high.")
    numeros = {c: _positivo(datos, c, donde) for c in ("espera_s", "max_tokens", "limite_minuto", "limite_dia")}
    return Proveedor(
        nombre, tuple(modelos), float(numeros["espera_s"]), int(numeros["max_tokens"]),
        int(numeros["limite_minuto"]), int(numeros["limite_dia"]), reinicio, razonamiento,
    )


@dataclass(frozen=True)
class Ajustes:
    proveedores: tuple[Proveedor, ...]  # En el orden en que se prueban.
    tiempo_total_s: float
    pausa_429_s: float

    @classmethod
    def de(cls, config: dict) -> "Ajustes":
        """Lee `chat` de config.yaml y rechaza cualquier proveedor o modelo que no sea de la lista cerrada."""
        datos = config.get("chat") or {}
        crudos = datos.get("proveedores")
        if not isinstance(crudos, list) or not crudos:
            raise ValueError("chat: faltan los «proveedores».")
        proveedores = tuple(_proveedor(p) for p in crudos)
        if len({p.nombre for p in proveedores}) != len(proveedores):
            raise ValueError("chat: hay un proveedor repetido.")
        total = float(_positivo(datos, "tiempo_total_s", "chat"))
        if sum(p.espera_s for p in proveedores) > total:  # Si no, unos colgados dejan sin turno a los siguientes.
            raise ValueError("chat: la suma de los «espera_s» no puede pasar de «tiempo_total_s».")
        return cls(proveedores, total, float(_positivo(datos, "pausa_429_s", "chat")))

    @property
    def modelos(self) -> tuple[str, ...]:
        return tuple(m for p in self.proveedores for m in p.modelos)


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # Una redirección llevaría la clave a otro equipo.
        return None


def enviar(url: str, cabeceras: dict, cuerpo: bytes, espera: float) -> tuple[int, bytes, dict]:
    """POST que devuelve (estado, cuerpo, cabeceras), también con error HTTP; sin red lanza OSError."""
    peticion = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method="POST")
    try:
        with urllib.request.build_opener(_SinRedireccion).open(peticion, timeout=espera) as respuesta:
            return respuesta.status, respuesta.read(MAXIMO_RESPUESTA), dict(respuesta.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(MAXIMO_RESPUESTA), dict(error.headers)


def _con_tope(enviar_a: Callable, argumentos: tuple, espera: float):
    """Corta a los `espera` segundos aunque el servidor vaya soltando bytes (el timeout del socket no lo hace)."""
    hecho: list = []

    def trabajar():
        try:
            hecho.append((True, enviar_a(*argumentos)))
        except Exception as error:  # noqa: BLE001  Se relanza en el hilo que pregunta.
            hecho.append((False, error))

    hilo = threading.Thread(target=trabajar, daemon=True)
    hilo.start()
    hilo.join(espera)
    if not hecho:
        raise TimeoutError
    bien, resultado = hecho[0]
    if not bien:
        raise resultado
    return resultado


def _pausa(cabeceras: dict, por_defecto: float, ahora: float) -> float:
    """Segundos que pide Retry-After (número o fecha HTTP); si no dice nada útil, `por_defecto`."""
    valor = next((v for k, v in cabeceras.items() if k.lower() == "retry-after"), None)
    if valor is None:
        return por_defecto
    try:
        segundos = float(valor)
    except ValueError:
        try:
            fecha = parsedate_to_datetime(valor)
            segundos = fecha.replace(tzinfo=fecha.tzinfo or UTC).timestamp() - ahora
        except (ValueError, TypeError, OverflowError):
            return por_defecto
    if not math.isfinite(segundos) or segundos <= 0:
        return por_defecto
    return min(segundos, MAXIMA_PAUSA)


def _cuerpo(proveedor: Proveedor, modelos: list[str], mensajes: list[dict]) -> bytes:
    datos: dict = {"messages": mensajes}
    if proveedor.nombre == "openrouter":
        datos["models"] = modelos  # OpenRouter pasa solo de un modelo al siguiente, en la misma petición.
    else:
        datos["model"] = modelos[0]
    datos["max_completion_tokens" if proveedor.nombre == "groq" else "max_tokens"] = proveedor.max_tokens
    if proveedor.razonamiento and proveedor.nombre != "openrouter":
        datos["reasoning_effort"] = proveedor.razonamiento
    if proveedor.nombre == "groq":
        datos["include_reasoning"] = False
    return json.dumps(datos).encode()


def _leer(estado: int, crudo: bytes) -> tuple[str | None, dict | None, int]:
    """(motivo del fallo, None, estado) o (None, respuesta en JSON con texto, estado)."""
    try:
        datos = json.loads(crudo)
    except (ValueError, RecursionError):
        datos = None
    error = datos.get("error") if isinstance(datos, dict) else None
    if estado == 200 and isinstance(error, dict):
        codigo = error.get("code")  # OpenRouter a veces avisa del fallo dentro de un 200.
        estado = codigo if isinstance(codigo, int) and codigo != 200 else 502
    # Gemini contesta a una clave mala con un 400.
    if estado in (401, 403) or (estado == 400 and (b"API_KEY_INVALID" in crudo or b"API key not valid" in crudo)):
        return "clave_rechazada", None, estado
    if estado == 402:
        return "pago", None, estado
    if estado == 429:
        metadatos = error.get("metadata") if isinstance(error, dict) else None
        fuente = metadatos.get("limit_source") if isinstance(metadatos, dict) else None
        saturado = isinstance(fuente, str) and fuente.startswith("upstream")  # No es tu cupo.
        return "caidos" if saturado else "cupo_remoto", None, estado
    if estado != 200 or not isinstance(datos, dict):
        return "caidos", None, estado
    try:
        texto = datos["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return "caidos", None, estado
    if not isinstance(texto, str) or not texto.strip():
        return "caidos", None, estado
    return None, datos, estado


class Chat:
    def __init__(
        self,
        ajustes: Ajustes,
        clave: Callable[[str], str | None],
        cupo: Cupo,
        enviar_a: Callable[[str, dict, bytes, float], tuple[int, bytes, dict]] = enviar,
        reloj: Callable[[], float] = time.monotonic,
    ):
        self.ajustes, self._clave, self.cupo, self._enviar, self._reloj = ajustes, clave, cupo, enviar_a, reloj
        self._fallando: dict[str, float] = {}  # Proveedor → hasta cuándo pasa al final de la cola.

    def orden(self, elegido: str | None = None) -> list[tuple[Proveedor, list[str]]]:
        """El orden de config.yaml o, con un modelo elegido, su proveedor y ese modelo primero."""
        orden = [(p, list(p.modelos)) for p in self.ajustes.proveedores]
        if elegido is None:
            return orden
        if elegido not in self.ajustes.modelos:
            raise ValueError("Ese modelo no está entre los permitidos.")
        primero = next(p for p in self.ajustes.proveedores if elegido in p.modelos)
        modelos = [elegido, *(m for m in primero.modelos if m != elegido)]
        return [(primero, modelos), *((p, m) for p, m in orden if p != primero)]

    def preguntar(self, mensajes: list[dict], elegido: str | None = None) -> Respuesta:
        """Un solo intento por proveedor, hasta que uno conteste o se acabe el tiempo total.

        Cada intento enviado, también el fallido, gasta el cupo de su proveedor.
        """
        orden = self.orden(elegido)  # Antes que nada: un modelo no permitido no gasta cupo.
        previsto = orden[0][0]
        if elegido is None:  # Quien acaba de fallar o colgarse no hace esperar otra vez: se pregunta el último.
            ahora = self._reloj()
            orden.sort(key=lambda par: self._fallando.get(par[0].nombre, ahora) > ahora)
        fin = self._reloj() + self.ajustes.tiempo_total_s
        fallos: list[tuple[str, str]] = []
        for proveedor, modelos in orden:
            restante = fin - self._reloj()
            if restante <= 0:
                fallos.append((proveedor.nombre, "sin_tiempo"))
                continue
            motivo, datos = self._intentar(proveedor, modelos, mensajes, min(proveedor.espera_s, restante))
            if motivo:
                if motivo in ("tiempo", "caidos"):
                    self._fallando[proveedor.nombre] = self._reloj() + self.ajustes.pausa_429_s
                fallos.append((proveedor.nombre, motivo))
                continue
            self._fallando.pop(proveedor.nombre, None)
            modelo = datos.get("model")
            modelo = modelo.removeprefix("models/") if isinstance(modelo, str) and modelo else modelos[0]
            de_reserva = proveedor != previsto or (
                proveedor.nombre == "openrouter" and modelo.removesuffix(":free") != modelos[0].removesuffix(":free")
            )
            self.cupo.anotar(proveedor.nombre, modelo)
            texto = datos["choices"][0]["message"]["content"]
            return Respuesta(texto, SERVICIOS[proveedor.nombre].titulo, modelo, de_reserva)
        raise ErrorChat(fallos)

    def _intentar(self, proveedor: Proveedor, modelos: list[str], mensajes: list[dict], espera: float):
        servicio = SERVICIOS[proveedor.nombre]
        clave = self._clave(servicio.clave)
        if not clave:
            return "sin_clave", None
        if motivo := self.cupo.reservar(
            proveedor.nombre, proveedor.limite_minuto, proveedor.limite_dia, proveedor.reinicio
        ):
            return motivo, None
        cabeceras = {
            "Authorization": f"Bearer {clave}", "Content-Type": "application/json",
            "User-Agent": "Nexa",  # El de urllib lo bloquea el cortafuegos de algún proveedor.
        }
        argumentos = (servicio.url, cabeceras, _cuerpo(proveedor, modelos, mensajes), espera)
        try:
            estado, crudo, devueltas = _con_tope(self._enviar, argumentos, espera)
        except TimeoutError:
            return "tiempo", None
        except (OSError, ValueError, HTTPException) as error:  # El texto del error podría llevar la clave.
            return "tiempo" if isinstance(getattr(error, "reason", None), TimeoutError) else "sin_conexion", None
        motivo, datos, estado = _leer(estado, crudo)
        if estado == 429:
            ahora = datetime.now(UTC).timestamp()
            self.cupo.pausar(proveedor.nombre, _pausa(devueltas, self.ajustes.pausa_429_s, ahora))
        return motivo, datos
