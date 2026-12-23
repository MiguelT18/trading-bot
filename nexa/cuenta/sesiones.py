"""Las sesiones abiertas, en memoria: al navegador solo va un identificador, nunca los tokens de Supabase."""

import re
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from nexa.cuenta.supabase import ErrorCuenta, Supabase

USUARIO = re.compile(r"[a-z0-9._-]{1,60}")
DURACION = 30 * 86_400  # Segundos; al reiniciar la API también hay que volver a entrar.
INTENTOS = 5  # Entradas fallidas por minuto antes de hacer esperar.


@dataclass
class Sesion:
    usuario: str
    nombre: str
    token: str
    refresco: str
    caduca: float  # Del token.
    fin: float  # De la sesión.


class Sesiones:
    def __init__(self, supabase: Supabase, reloj: Callable[[], float] = time.time):
        self.supabase, self._reloj = supabase, reloj
        self._abiertas: dict[str, Sesion] = {}
        self._fallos: list[float] = []
        self._cerrojo = threading.Lock()  # También evita refrescar dos veces con el mismo token.

    def _sesion(self, datos, usuario: str, fin: float) -> Sesion:
        try:
            meta = datos["user"].get("user_metadata") or {}
            return Sesion(
                usuario, str(meta.get("nombre") or usuario), str(datos["access_token"]), str(datos["refresh_token"]),
                self._reloj() + float(datos["expires_in"]), fin,
            )
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ErrorCuenta("Supabase contestó algo inesperado.") from None

    def entrar(self, usuario, contrasena) -> tuple[str, Sesion]:
        if not isinstance(usuario, str) or not isinstance(contrasena, str) or not 0 < len(contrasena) <= 200:
            raise ErrorCuenta("Escribe tu usuario y tu contraseña.", 400)
        usuario = usuario.strip().lower()
        if not USUARIO.fullmatch(usuario):
            raise ErrorCuenta("Usuario o contraseña incorrectos.", 401)
        with self._cerrojo:
            ahora = self._reloj()
            self._fallos = [t for t in self._fallos if ahora - t < 60]
            if len(self._fallos) >= INTENTOS:
                raise ErrorCuenta("Demasiados intentos. Espera un minuto.", 429)
            try:
                sesion = self._sesion(self.supabase.entrar(usuario, contrasena), usuario, ahora + DURACION)
            except ErrorCuenta as error:
                if error.estado == 401:
                    self._fallos.append(ahora)
                raise
            identificador = secrets.token_urlsafe(32)
            self._abiertas[identificador] = sesion
            return identificador, sesion

    def de(self, identificador: str | None) -> Sesion | None:
        """La sesión con el token al día, o None si hay que volver a entrar."""
        with self._cerrojo:
            sesion = self._abiertas.get(identificador or "")
            if sesion is None:
                return None
            ahora = self._reloj()
            if ahora >= sesion.fin:
                del self._abiertas[identificador]
                return None
            if ahora >= sesion.caduca - 60:
                try:
                    datos = self.supabase.refrescar(sesion.refresco)
                    sesion = self._sesion(datos, sesion.usuario, sesion.fin)
                except ErrorCuenta as error:
                    if error.estado in (400, 401, 403):  # La cuenta ya no vale.
                        del self._abiertas[identificador]
                        return None
                    raise  # Sin conexión: la sesión sigue para el siguiente intento.
                self._abiertas[identificador] = sesion
            return sesion

    def salir(self, identificador: str | None) -> None:
        with self._cerrojo:
            sesion = self._abiertas.pop(identificador or "", None)
        if sesion:
            try:
                self.supabase.salir(sesion.token)
            except ErrorCuenta:
                pass  # Ya se olvidó aquí, que es lo que importa en este equipo.
