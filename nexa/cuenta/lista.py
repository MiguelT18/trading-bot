"""Lista de espera: valida la solicitud, frena a los bots y la inserta en `solicitudes` con la clave pública."""

import re
import threading
import time
from collections.abc import Callable

from nexa.cuenta.supabase import ErrorCuenta, Supabase

CORREO = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")  # La misma forma que exige la tabla.
NOMBRE_MAXIMO, CORREO_MAXIMO = 120, 254
VENTANA_VISITANTE_S, TOPE_VISITANTE = 600, 5  # (supuesto)
VENTANA_TOTAL_S, TOPE_TOTAL = 3600, 30  # (supuesto)


def limpiar(nombre, correo) -> tuple[str, str]:
    """Nombre sin espacios de más y correo en minúsculas, o `ErrorCuenta` 400."""
    nombre = " ".join(nombre.split()) if isinstance(nombre, str) else ""
    correo = correo.strip().lower() if isinstance(correo, str) else ""
    if not nombre or len(nombre) > NOMBRE_MAXIMO or not nombre.isprintable():
        raise ErrorCuenta("Escribe tu nombre completo.", 400)
    if len(correo) > CORREO_MAXIMO or not correo.isprintable() or not CORREO.fullmatch(correo):
        raise ErrorCuenta("Escribe un correo válido.", 400)
    return nombre, correo


class Lista:
    """El límite de envíos vive en memoria: se reinicia con la API."""

    def __init__(self, supabase: Supabase, reloj: Callable[[], float] = time.monotonic):
        self._supabase, self._reloj = supabase, reloj
        self._envios: list[tuple[float, str]] = []
        self._cerrojo = threading.Lock()

    def _anotar(self, visitante: str) -> None:
        with self._cerrojo:
            ahora = self._reloj()
            self._envios = [e for e in self._envios if ahora - e[0] < VENTANA_TOTAL_S]
            suyos = sum(1 for cuando, de in self._envios if de == visitante and ahora - cuando < VENTANA_VISITANTE_S)
            if suyos >= TOPE_VISITANTE or len(self._envios) >= TOPE_TOTAL:
                raise ErrorCuenta("Demasiados envíos. Espera unos minutos y vuelve a intentarlo.", 429)
            self._envios.append((ahora, visitante))

    def apuntar(self, datos: dict, visitante: str) -> None:
        """No dice si el correo ya estaba: quien pregunta recibe lo mismo en los dos casos."""
        if datos.get("web"):  # Campo trampa: solo lo rellena un bot, y cree que ha entrado.
            return
        nombre, correo = limpiar(datos.get("nombre"), datos.get("correo"))
        self._anotar(visitante)
        try:
            self._supabase.insertar("solicitudes", None, {"nombre_completo": nombre, "correo": correo})
        except ErrorCuenta as error:
            if error.estado != 409:  # 409: ya había una solicitud pendiente con ese correo.
                raise ErrorCuenta("No se pudo enviar. Vuelve a intentarlo en un momento.") from None
