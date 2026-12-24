"""Las sesiones abiertas: al navegador solo va un identificador, nunca los tokens de Supabase."""

import re
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from nexa.cuenta.recordadas import Recordadas
from nexa.cuenta.supabase import ErrorCuenta, Supabase

USUARIO = re.compile(r"[a-z0-9._-]{1,60}")
USUARIO_NUEVO = re.compile(r"[a-z0-9._-]{3,30}")  # La misma regla que la función de la migración 0005.
CONTRASENA_MINIMA, CONTRASENA_MAXIMA = 8, 72  # Supabase no mira más allá de 72.
DURACION = 30 * 86_400  # Segundos. Sin «Recordarme», reiniciar la API obliga a volver a entrar.
INTENTOS = 5  # Entradas fallidas por minuto antes de hacer esperar.


@dataclass
class Sesion:
    usuario: str
    nombre: str
    token: str
    refresco: str
    caduca: float  # Del token.
    fin: float  # De la sesión.
    recordada: bool = False


class Sesiones:
    def __init__(self, supabase: Supabase, reloj: Callable[[], float] = time.time, recordadas: Recordadas | None = None):
        self.supabase, self._reloj, self._recordadas = supabase, reloj, recordadas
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

    def _recordar(self, identificador: str, sesion: Sesion) -> None:
        if sesion.recordada and self._recordadas:
            fila = {"usuario": sesion.usuario, "nombre": sesion.nombre, "refresco": sesion.refresco, "fin": sesion.fin}
            self._recordadas.guardar(identificador, fila, self._reloj())

    def _olvidar(self, identificador: str) -> None:
        self._abiertas.pop(identificador, None)
        if self._recordadas:
            self._recordadas.olvidar(identificador)

    def _recuperar(self, identificador: str) -> Sesion | None:
        """Una sesión recordada de antes de reiniciar. Sin token: `de` lo renueva enseguida."""
        fila = self._recordadas.leer(identificador) if self._recordadas and identificador else None
        try:
            return Sesion(str(fila["usuario"]), str(fila["nombre"]), "", str(fila["refresco"]), 0.0,
                          float(fila["fin"]), True) if fila else None
        except (KeyError, TypeError, ValueError):
            return None

    def entrar(self, usuario, contrasena, recordar: bool = False) -> tuple[str, Sesion]:
        if not isinstance(usuario, str) or not isinstance(contrasena, str) or not 0 < len(contrasena) <= 200:
            raise ErrorCuenta("Escribe tu usuario y tu contraseña.", 400)
        usuario = usuario.strip().lower()
        if not USUARIO.fullmatch(usuario):
            raise ErrorCuenta("Usuario o contraseña incorrectos.", 401)
        with self._cerrojo:
            ahora = self._reloj()
            sesion = self._sesion(self._comprobar(usuario, contrasena), usuario, ahora + DURACION)
            identificador = secrets.token_urlsafe(32)
            sesion.recordada = recordar
            self._abiertas[identificador] = sesion
            self._recordar(identificador, sesion)
            return identificador, sesion

    def _comprobar(self, usuario: str, contrasena: str) -> dict:
        """Entra en Supabase, con el freno a las contraseñas probadas a ciegas. Con el cerrojo puesto."""
        ahora = self._reloj()
        self._fallos = [t for t in self._fallos if ahora - t < 60]
        if len(self._fallos) >= INTENTOS:
            raise ErrorCuenta("Demasiados intentos. Espera un minuto.", 429)
        try:
            return self.supabase.entrar(usuario, contrasena)
        except ErrorCuenta as error:
            if error.estado == 401:
                self._fallos.append(ahora)
            raise

    def _confirmar(self, identificador: str, contrasena) -> Sesion:
        """La sesión, renovada tras comprobar la contraseña actual. Con el cerrojo puesto."""
        sesion = self._abiertas[identificador]
        if not isinstance(contrasena, str) or not 0 < len(contrasena) <= 200:
            raise ErrorCuenta("Escribe tu contraseña actual.", 400)
        try:
            datos = self._comprobar(sesion.usuario, contrasena)
        except ErrorCuenta as error:
            if error.estado == 401:  # Un 401 cerraría la sesión en la app.
                raise ErrorCuenta("La contraseña actual no es correcta.", 400) from None
            raise
        nueva = self._sesion(datos, sesion.usuario, sesion.fin)
        nueva.recordada = sesion.recordada
        self._guardar(identificador, nueva)
        return nueva

    def _guardar(self, identificador: str, sesion: Sesion) -> None:
        self._abiertas[identificador] = sesion
        self._recordar(identificador, sesion)

    def cambiar_nombre(self, identificador: str, nombre) -> Sesion:
        nombre = " ".join(nombre.split()) if isinstance(nombre, str) else ""
        if not 0 < len(nombre) <= 60:
            raise ErrorCuenta("Escribe un nombre de 1 a 60 letras.", 400)
        sesion = self.de(identificador)
        self.supabase.actualizar_usuario(sesion.token, {"data": {"nombre": nombre}})
        with self._cerrojo:
            sesion.nombre = nombre
            self._recordar(identificador, sesion)
        return sesion

    def cambiar_usuario(self, identificador: str, nuevo, contrasena) -> Sesion:
        nuevo = nuevo.strip().lower() if isinstance(nuevo, str) else ""
        if not USUARIO_NUEVO.fullmatch(nuevo):
            raise ErrorCuenta("El usuario lleva de 3 a 30 letras sin tilde, números, punto o guion.", 400)
        self.de(identificador)
        with self._cerrojo:
            sesion = self._confirmar(identificador, contrasena)
            self.supabase.cambiar_usuario(sesion.token, nuevo)
            sesion.usuario = nuevo
            self._recordar(identificador, sesion)
            return sesion

    def cambiar_contrasena(self, identificador: str, actual, nueva) -> None:
        if not isinstance(nueva, str) or not CONTRASENA_MINIMA <= len(nueva) <= CONTRASENA_MAXIMA:
            raise ErrorCuenta(f"La contraseña nueva lleva de {CONTRASENA_MINIMA} a {CONTRASENA_MAXIMA} caracteres.", 400)
        if nueva == actual:
            raise ErrorCuenta("La contraseña nueva es igual que la actual.", 400)
        self.de(identificador)
        with self._cerrojo:
            sesion = self._confirmar(identificador, actual)
            self.supabase.actualizar_usuario(sesion.token, {"password": nueva})
            try:
                self.supabase.salir_de_las_demas(sesion.token)
            except ErrorCuenta:
                pass  # La contraseña ya cambió: decir que falló sería mentir.

    def de(self, identificador: str | None) -> Sesion | None:
        """La sesión con el token al día, o None si hay que volver a entrar."""
        with self._cerrojo:
            sesion = self._abiertas.get(identificador or "") or self._recuperar(identificador or "")
            if sesion is None:
                return None
            ahora = self._reloj()
            if ahora >= sesion.fin:
                self._olvidar(identificador)
                return None
            if ahora >= sesion.caduca - 60:
                try:
                    datos = self.supabase.refrescar(sesion.refresco)
                    nueva = self._sesion(datos, sesion.usuario, sesion.fin)
                    nueva.recordada, sesion = sesion.recordada, nueva
                except ErrorCuenta as error:
                    if error.estado in (400, 401, 403):  # La cuenta ya no vale.
                        self._olvidar(identificador)
                        return None
                    raise  # Sin conexión: la sesión sigue para el siguiente intento.
                self._abiertas[identificador] = sesion
                self._recordar(identificador, sesion)  # Supabase cambia el token de renovación cada vez.
            return sesion

    def salir(self, identificador: str | None) -> None:
        try:
            sesion = self.de(identificador)  # También la recordada que aún no se había usado.
        except ErrorCuenta:
            sesion = None
        with self._cerrojo:
            self._olvidar(identificador or "")
        if sesion:
            try:
                self.supabase.salir(sesion.token)
            except ErrorCuenta:
                pass  # Ya se olvidó aquí, que es lo que importa en este equipo.
