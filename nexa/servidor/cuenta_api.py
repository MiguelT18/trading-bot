"""Las rutas de cuenta de la API: iniciar sesión, guardar operaciones y ver el perfil (DEC-072)."""

import json
from collections.abc import Callable
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from pathlib import Path

from nexa.cuenta import foto as fotos
from nexa.cuenta.lista import Lista
from nexa.cuenta.recordadas import Recordadas, archivo_de_sesiones
from nexa.cuenta.registro import Registro, leer_operacion
from nexa.cuenta.sesiones import DURACION, Sesion, Sesiones
from nexa.cuenta.supabase import ErrorCuenta, Supabase
from nexa.operar.seguridad import leer_env

COOKIE = "nexa_sesion"
VARIABLES = ("SUPABASE_URL", "SUPABASE_ANON_KEY")
RUTAS_GET = ("/api/sesion", "/api/cuenta", "/api/operaciones", "/api/perfil", "/api/chats")
RUTAS_POST = (
    "/api/sesion", "/api/sesion/salir", "/api/operaciones", "/api/operaciones/cerrar", "/api/operaciones/borrar",
    "/api/registro/borrar", "/api/chats/borrar", "/api/chats/reaccion",
    "/api/cuenta/nombre", "/api/cuenta/usuario", "/api/cuenta/contrasena", "/api/cuenta/foto",
)


def galleta(identificador: str, segundos: int | None = DURACION) -> str:
    """Sin segundos, el navegador la borra al cerrarse."""
    duracion = "" if segundos is None else f"; Max-Age={segundos}"
    return f"{COOKIE}={identificador}; HttpOnly; SameSite=Strict; Path=/api{duracion}"


def identificador(cabecera: str | None) -> str | None:
    try:
        valor = SimpleCookie(cabecera or "").get(COOKIE)
    except CookieError:
        return None
    return valor.value if valor else None


class Cuenta:
    def __init__(self, supabase: Supabase, recordadas: Recordadas | None = None):
        self.sesiones, self.registro = Sesiones(supabase, recordadas=recordadas), Registro(supabase)
        self.lista = Lista(supabase)

    @classmethod
    def de_env(cls, archivo: Path = Path(".env")) -> "Cuenta | None":
        """None si faltan las variables: la app funciona entonces sin cuentas. Se leen solo de .env."""
        valores = leer_env(archivo, VARIABLES, entorno=False)
        if not all(valores.get(v) for v in VARIABLES):
            return None
        return cls(Supabase(*(valores[v] for v in VARIABLES)), Recordadas(archivo_de_sesiones()))

    def sesion(self, cabecera: str | None) -> Sesion:
        sesion = self.sesiones.de(identificador(cabecera))
        if sesion is None:
            raise ErrorCuenta("Tu sesión terminó. Recarga la página para iniciar sesión.", 401)
        return sesion


def apuntar(cuenta: Cuenta | None, cuerpo: bytes, visitante: str) -> tuple[int, dict]:
    """La lista de espera: se usa sin sesión y no crea cuenta ni da acceso."""
    try:
        if cuenta is None:
            raise ErrorCuenta("La lista de espera no está disponible ahora.", 503)
        try:
            datos = json.loads(cuerpo)
        except (ValueError, RecursionError):
            raise ErrorCuenta("El cuerpo no es JSON.", 400) from None
        if not isinstance(datos, dict):
            raise ErrorCuenta("El cuerpo debe ser un objeto JSON.", 400)
        cuenta.lista.apuntar(datos, visitante)
        return HTTPStatus.OK, {}
    except ErrorCuenta as error:
        return error.estado, {"error": str(error)}


def atender(
    cuenta: Cuenta | None, metodo: str, ruta: str, cuerpo: bytes, cookie: str | None,
    completar: Callable[[dict], dict],
) -> tuple[int, dict, str | None]:
    """(estado, respuesta, cookie nueva o None). `completar` añade a la operación lo que calcula Nexa."""
    try:
        if ruta == "/api/sesion" and metodo == "GET":
            sesion = cuenta.sesiones.de(identificador(cookie)) if cuenta else None
            usuario = sesion and {"usuario": sesion.usuario, "nombre": sesion.nombre}
            return HTTPStatus.OK, {"activa": cuenta is not None, "usuario": usuario}, None
        if cuenta is None:
            raise ErrorCuenta("Las cuentas no están configuradas.", 503)
        datos = {}
        if metodo == "POST":
            try:
                datos = json.loads(cuerpo)
            except (ValueError, RecursionError):
                raise ErrorCuenta("El cuerpo no es JSON.", 400) from None
            if not isinstance(datos, dict):
                raise ErrorCuenta("El cuerpo debe ser un objeto JSON.", 400)
        if ruta == "/api/sesion":
            recordar = datos.get("recordar") is True
            nuevo, sesion = cuenta.sesiones.entrar(datos.get("usuario"), datos.get("contrasena"), recordar)
            cuerpo_nuevo = {"usuario": {"usuario": sesion.usuario, "nombre": sesion.nombre}}
            return HTTPStatus.OK, cuerpo_nuevo, galleta(nuevo, DURACION if recordar else None)
        if ruta == "/api/sesion/salir":
            cuenta.sesiones.salir(identificador(cookie))
            return HTTPStatus.OK, {}, galleta("", 0)
        sesion, registro = cuenta.sesion(cookie), cuenta.registro
        if ruta.startswith("/api/cuenta"):
            return HTTPStatus.OK, _de_la_cuenta(cuenta, identificador(cookie), sesion, ruta, datos), None
        if ruta == "/api/perfil":
            return HTTPStatus.OK, registro.perfil(sesion), None
        if ruta == "/api/chats":
            return HTTPStatus.OK, {"conversaciones": registro.conversaciones(sesion)}, None
        if ruta == "/api/operaciones" and metodo == "GET":
            return HTTPStatus.OK, {"operaciones": registro.operaciones(sesion)[:50]}, None
        if ruta == "/api/chats/borrar":
            registro.borrar_chats(sesion, datos.get("ids"))
        elif ruta == "/api/chats/reaccion":
            registro.reaccionar(sesion, datos.get("id"), datos.get("de"), datos.get("reaccion"))
        elif ruta == "/api/operaciones":
            registro.guardar_operacion(sesion, completar(datos))
        elif ruta == "/api/operaciones/cerrar":
            registro.cerrar(sesion, datos.get("id"), datos.get("salida"))
        elif ruta == "/api/operaciones/borrar":
            registro.borrar_operacion(sesion, datos.get("id"))
        elif datos.get("confirmar") is True:
            registro.borrar_todo(sesion)
        else:
            raise ErrorCuenta("Falta confirmar el borrado.", 400)
        return HTTPStatus.OK, {}, None
    except ErrorCuenta as error:
        # Un 4xx de Supabase sobre los datos es un fallo nuestro, no de la sesión del navegador.
        estado = error.estado if error.estado in (400, 401, 404, 409, 429, 503) else HTTPStatus.BAD_GATEWAY
        return estado, {"error": str(error), **({"codigo": "sesion"} if estado == 401 else {})}, None


def _de_la_cuenta(cuenta: Cuenta, clave: str, sesion: Sesion, ruta: str, datos: dict) -> dict:
    """Las rutas de «Tu cuenta»: ver y cambiar el nombre, el usuario, la contraseña y la foto."""
    sesiones = cuenta.sesiones
    if ruta == "/api/cuenta/nombre":
        sesion = sesiones.cambiar_nombre(clave, datos.get("nombre"))
    elif ruta == "/api/cuenta/usuario":
        sesion = sesiones.cambiar_usuario(clave, datos.get("usuario"), datos.get("contrasena"))
    elif ruta == "/api/cuenta/contrasena":
        sesiones.cambiar_contrasena(clave, datos.get("actual"), datos.get("nueva"))
    elif ruta == "/api/cuenta/foto":
        fotos.guardar(sesiones.supabase, sesion.token, datos.get("foto"))
        return {"foto": datos.get("foto")}
    respuesta = {"usuario": sesion.usuario, "nombre": sesion.nombre}
    if ruta == "/api/cuenta":
        respuesta["foto"] = fotos.leer(sesiones.supabase, sesion.token)
    return respuesta


def leer_nueva(datos: dict, config: dict, temporalidades) -> dict:
    return leer_operacion(datos, config["mercados"], temporalidades)
