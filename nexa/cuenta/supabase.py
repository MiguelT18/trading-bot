"""La API de Supabase con la clave pública y el token de cada persona: nunca con la clave de servicio (DEC-072)."""

import base64
import json
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from http.client import HTTPException

from nexa.operar.binance import enviar_sin_redireccion

DOMINIO = "usuarios.zentora"  # El correo interno de cada usuario (scripts/alta_usuario.py).


class ErrorCuenta(Exception):
    """No se pudo. El mensaje es fijo: nunca lleva claves, tokens ni lo que contestó el servidor."""

    def __init__(self, mensaje: str, estado: int = 502):
        super().__init__(mensaje)
        self.estado = estado


def es_de_servicio(clave: str) -> bool:
    """La clave de servicio salta las reglas por fila: usarla aquí dejaría ver los datos de todos."""
    if clave.startswith("sb_secret_"):
        return True
    try:
        medio = clave.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(medio + "=" * (-len(medio) % 4)))["role"] != "anon"
    except (IndexError, ValueError, KeyError, TypeError):
        return False


class Supabase:
    def __init__(self, url: str, clave: str, enviar: Callable = enviar_sin_redireccion):
        partes = urllib.parse.urlsplit(url)
        if partes.scheme != "https" or not (partes.hostname or "").endswith(".supabase.co"):
            raise ValueError("SUPABASE_URL debe ser https://….supabase.co")
        if not clave or es_de_servicio(clave):
            raise ValueError("SUPABASE_ANON_KEY debe ser la clave pública («anon» o «publishable»), no la de servicio.")
        self._url, self._clave, self._enviar = f"https://{partes.netloc}", clave, enviar

    def _pedir(self, metodo: str, ruta: str, token: str | None = None, cuerpo=None, preferir: str = ""):
        cabeceras = {"apikey": self._clave, "Content-Type": "application/json"}
        if token:
            cabeceras["Authorization"] = f"Bearer {token}"
        if preferir:
            cabeceras["Prefer"] = preferir
        datos = None if cuerpo is None else json.dumps(cuerpo).encode()
        peticion = urllib.request.Request(self._url + ruta, data=datos, method=metodo, headers=cabeceras)
        try:
            crudo = self._enviar(peticion)
            return json.loads(crudo) if crudo else None
        except urllib.error.HTTPError as error:
            if error.code == 404 and ruta.startswith("/rest/"):  # La tabla no existe: falta la migración.
                cual = "0005_cuenta" if "perfiles" in ruta or "cambiar_usuario" in ruta else "0003_perfil"
                raise ErrorCuenta(f"Falta preparar Supabase: ejecuta supabase/migrations/{cual}.sql "
                                  "en su SQL Editor.", 503) from None
            raise ErrorCuenta(f"Supabase rechazó la petición ({error.code}).", error.code) from None
        except (OSError, ValueError, HTTPException):
            raise ErrorCuenta("Supabase no responde. Comprueba tu conexión.") from None

    def entrar(self, usuario: str, contrasena: str) -> dict:
        try:
            return self._pedir("POST", "/auth/v1/token?grant_type=password",
                               cuerpo={"email": f"{usuario}@{DOMINIO}", "password": contrasena})
        except ErrorCuenta as error:
            if error.estado in (400, 401, 403, 422):
                raise ErrorCuenta("Usuario o contraseña incorrectos.", 401) from None
            raise

    def refrescar(self, token: str) -> dict:
        return self._pedir("POST", "/auth/v1/token?grant_type=refresh_token", cuerpo={"refresh_token": token})

    def salir(self, token: str) -> None:
        self._pedir("POST", "/auth/v1/logout?scope=local", token)

    def actualizar_usuario(self, token: str, cambios: dict) -> None:
        """La contraseña o los datos de quien tiene la sesión."""
        self._pedir("PUT", "/auth/v1/user", token, cambios)

    def salir_de_las_demas(self, token: str) -> None:
        self._pedir("POST", "/auth/v1/logout?scope=others", token)

    def cambiar_usuario(self, token: str, nuevo: str) -> None:
        """Función de la migración 0005: el usuario de entrada es el correo interno, que la API pública no cambia."""
        try:
            self._pedir("POST", "/rest/v1/rpc/cambiar_usuario", token, {"nuevo": nuevo})
        except ErrorCuenta as error:
            if error.estado == 409:
                raise ErrorCuenta("Ese usuario ya está cogido.", 409) from None
            raise

    def poner(self, tabla: str, token: str, fila: dict) -> None:
        """Inserta, o cambia la fila que ya haya con la misma clave."""
        self._pedir("POST", f"/rest/v1/{tabla}", token, fila, "resolution=merge-duplicates,return=minimal")

    def leer(self, tabla: str, token: str, **filtros) -> list[dict]:
        filas = self._pedir("GET", f"/rest/v1/{tabla}?{urllib.parse.urlencode(filtros)}", token)
        if not isinstance(filas, list):
            raise ErrorCuenta("Supabase contestó algo inesperado.")
        return filas

    def insertar(self, tabla: str, token: str, fila: dict) -> None:
        self._pedir("POST", f"/rest/v1/{tabla}", token, fila, "return=minimal")

    def cambiar(self, tabla: str, token: str, cambios: dict, **filtros) -> list[dict]:
        ruta = f"/rest/v1/{tabla}?{urllib.parse.urlencode(filtros)}"
        return self._pedir("PATCH", ruta, token, cambios, "return=representation") or []

    def borrar(self, tabla: str, token: str, **filtros) -> None:
        self._pedir("DELETE", f"/rest/v1/{tabla}?{urllib.parse.urlencode(filtros)}", token, preferir="return=minimal")
