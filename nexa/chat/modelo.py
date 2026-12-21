"""Conexión con el modelo de lenguaje del chat: OpenRouter, solo modelos gratuitos y con cupo propio (E7.4-a, DEC-066)."""

import json
import os
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

URL = "https://openrouter.ai/api/v1/chat/completions"
CLAVE = "OPENROUTER_API_KEY"
MAXIMO_MODELOS = 3  # OpenRouter no admite más en la lista de reservas.
MAXIMO_RESPUESTA = 1_000_000  # Bytes que se leen de una respuesta.

MENSAJES = {
    "sin_clave": "Falta la clave de OpenRouter: ponla como OPENROUTER_API_KEY en el archivo .env. "
    "El resto de Zentora sigue funcionando.",
    "cupo_minuto": "Demasiadas preguntas seguidas: espera un minuto y vuelve a intentarlo.",
    "cupo_dia": "Se acabó el cupo gratuito de preguntas de hoy. Se renueva a las 00:00 UTC.",
    "cupo_remoto": "OpenRouter dice que el cupo gratuito se agotó. Prueba más tarde.",
    "caidos": "Los modelos gratuitos no responden ahora (puede que estén saturados). Prueba en unos minutos.",
    "sin_conexion": "No hay conexión con OpenRouter. Comprueba tu internet.",
    "clave_rechazada": "OpenRouter no acepta la clave. Revisa OPENROUTER_API_KEY en el archivo .env.",
    "pago": "OpenRouter pide crédito para ese modelo. Nexa solo usa modelos gratuitos: revisa «chat» en config.yaml.",
}


class ErrorChat(Exception):
    """Algo impide contestar. El mensaje es fijo: nunca lleva la clave ni lo que contestó el servidor."""

    def __init__(self, codigo: str):
        super().__init__(MENSAJES[codigo])
        self.codigo = codigo


@dataclass(frozen=True)
class Respuesta:
    texto: str
    modelo: str  # El que contestó, según OpenRouter.
    de_reserva: bool  # No fue el principal.


@dataclass(frozen=True)
class Ajustes:
    modelo: str
    reservas: tuple[str, ...]
    espera_s: float
    max_tokens: int
    limite_minuto: int
    limite_dia: int

    @classmethod
    def de(cls, config: dict) -> "Ajustes":
        """Lee `chat` de config.yaml. Un modelo que no acabe en «:free» se rechaza: OpenRouter lo cobraría."""
        datos = config.get("chat") or {}
        modelos = [datos.get("modelo"), *(datos.get("reservas") or [])]
        for nombre in modelos:
            if not isinstance(nombre, str) or not nombre.endswith(":free") or nombre == ":free":
                raise ValueError(f"chat: «{nombre}» no es un modelo gratuito (debe acabar en «:free»).")
        if len(set(modelos)) != len(modelos):
            raise ValueError("chat: hay un modelo repetido.")
        if len(modelos) > MAXIMO_MODELOS:
            raise ValueError(f"chat: como mucho {MAXIMO_MODELOS} modelos entre el principal y las reservas.")
        numeros = {}
        for campo in ("espera_s", "max_tokens", "limite_minuto", "limite_dia"):
            valor = datos.get(campo)
            if isinstance(valor, bool) or not isinstance(valor, int | float) or valor <= 0:
                raise ValueError(f"chat: «{campo}» debe ser un número mayor que 0.")
            numeros[campo] = valor
        return cls(
            modelos[0], tuple(modelos[1:]), float(numeros["espera_s"]), int(numeros["max_tokens"]),
            int(numeros["limite_minuto"]), int(numeros["limite_dia"]),
        )

    @property
    def modelos(self) -> tuple[str, ...]:
        return (self.modelo, *self.reservas)


class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # Una redirección llevaría la clave a otro equipo.
        return None


def enviar(url: str, cabeceras: dict, cuerpo: bytes, espera: float) -> tuple[int, bytes]:
    """POST que devuelve (estado, cuerpo), también con error HTTP; sin red lanza OSError."""
    peticion = urllib.request.Request(url, data=cuerpo, headers=cabeceras, method="POST")
    try:
        with urllib.request.build_opener(_SinRedireccion).open(peticion, timeout=espera) as respuesta:
            return respuesta.status, respuesta.read(MAXIMO_RESPUESTA)
    except urllib.error.HTTPError as error:
        return error.code, error.read(MAXIMO_RESPUESTA)


class Cupo:
    """Cuenta las peticiones de toda la cuenta (también las fallidas) y lo guarda para que un reinicio no lo olvide."""

    def __init__(self, archivo: Path, por_minuto: int, por_dia: int, reloj: Callable[[], float] = time.time):
        self.archivo, self.por_minuto, self.por_dia, self._reloj = archivo, por_minuto, por_dia, reloj
        self._cerrojo = threading.Lock()

    def _leer(self) -> dict:
        try:
            datos = json.loads(self.archivo.read_text(encoding="utf-8"))
            return datos if isinstance(datos, dict) else {}
        except (OSError, ValueError):
            return {}

    def _guardar(self, datos: dict) -> None:
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")
        os.replace(temporal, self.archivo)

    def reservar(self) -> None:
        """Gasta una petición antes de enviarla; si no queda cupo lanza ErrorChat sin gastar nada."""
        with self._cerrojo:
            ahora = self._reloj()
            dia = datetime.fromtimestamp(ahora, UTC).strftime("%Y-%m-%d")
            datos = self._leer()
            hoy = datos.get("n", 0) if datos.get("dia") == dia else 0
            recientes = [t for t in datos.get("recientes", []) if isinstance(t, int | float) and 0 <= ahora - t < 60]
            if hoy >= self.por_dia:
                raise ErrorChat("cupo_dia")
            if len(recientes) >= self.por_minuto:
                raise ErrorChat("cupo_minuto")
            self._guardar({**datos, "dia": dia, "n": hoy + 1, "recientes": [*recientes, ahora]})

    def anotar_modelo(self, modelo: str) -> None:
        with self._cerrojo:
            self._guardar({**self._leer(), "modelo": modelo, "momento": self._reloj()})

    def ultimo_modelo(self) -> str | None:
        modelo = self._leer().get("modelo")
        return modelo if isinstance(modelo, str) else None


class Chat:
    def __init__(
        self,
        ajustes: Ajustes,
        clave: Callable[[], str | None],
        cupo: Cupo,
        enviar_a: Callable[[str, dict, bytes, float], tuple[int, bytes]] = enviar,
        url: str = URL,
    ):
        self.ajustes, self._clave, self.cupo, self._enviar, self._url = ajustes, clave, cupo, enviar_a, url

    def lista(self, elegido: str | None = None) -> list[str]:
        """El orden de los modelos: el automático, o el elegido primero y los demás de reserva."""
        if elegido is None:
            return list(self.ajustes.modelos)
        if elegido not in self.ajustes.modelos:
            raise ValueError("Ese modelo no está entre los permitidos.")
        return [elegido, *(m for m in self.ajustes.modelos if m != elegido)]

    def preguntar(self, mensajes: list[dict], elegido: str | None = None) -> Respuesta:
        """Una sola petición, con la lista de modelos: OpenRouter pasa a la reserva si falla el principal.

        No se reintenta nunca: cada intento, también el fallido, gasta cupo.
        """
        modelos = self.lista(elegido)  # Antes que nada: un modelo no permitido no gasta cupo.
        clave = self._clave()
        if not clave:
            raise ErrorChat("sin_clave")
        self.cupo.reservar()
        cuerpo = json.dumps({
            "models": modelos,
            "messages": mensajes,
            "max_tokens": self.ajustes.max_tokens,
        }).encode()
        cabeceras = {"Authorization": f"Bearer {clave}", "Content-Type": "application/json"}
        try:
            estado, crudo = self._enviar(self._url, cabeceras, cuerpo, self.ajustes.espera_s)
        except (OSError, TimeoutError):
            raise ErrorChat("sin_conexion") from None
        respuesta = self._leer(estado, crudo)
        self.cupo.anotar_modelo(respuesta.modelo)
        return respuesta

    @staticmethod
    def _saturados(datos) -> bool:
        error = datos.get("error") if isinstance(datos, dict) else None
        metadatos = error.get("metadata") if isinstance(error, dict) else None
        fuente = metadatos.get("limit_source") if isinstance(metadatos, dict) else None
        return isinstance(fuente, str) and fuente.startswith("upstream")

    def _leer(self, estado: int, crudo: bytes) -> Respuesta:
        try:
            datos = json.loads(crudo)
        except ValueError:
            datos = None
        if estado == 200 and isinstance(datos, dict) and isinstance(datos.get("error"), dict):
            codigo = datos["error"].get("code")  # OpenRouter a veces avisa del fallo dentro de un 200.
            estado = codigo if isinstance(codigo, int) and codigo != 200 else 502
        if estado in (401, 403):
            raise ErrorChat("clave_rechazada")
        if estado == 402:
            raise ErrorChat("pago")
        if estado == 429:  # Con «upstream», no es tu cupo: los proveedores gratuitos están saturados.
            raise ErrorChat("caidos" if self._saturados(datos) else "cupo_remoto")
        if estado != 200 or not isinstance(datos, dict):
            raise ErrorChat("caidos")
        try:
            texto = datos["choices"][0]["message"]["content"]
            modelo = datos["model"]
        except (KeyError, IndexError, TypeError):
            raise ErrorChat("caidos") from None
        if not isinstance(texto, str) or not texto.strip() or not isinstance(modelo, str):
            raise ErrorChat("caidos")
        return Respuesta(texto, modelo, modelo.removesuffix(":free") != self.ajustes.modelo.removesuffix(":free"))
