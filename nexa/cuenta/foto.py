"""La foto de perfil: un JPEG pequeño que la app ya manda recortado, guardado en la tabla `perfiles`."""

import base64
import binascii

from nexa.cuenta.supabase import ErrorCuenta, Supabase

PREFIJO = "data:image/jpeg;base64,"
MAXIMO = 30_000  # Caracteres: cabe en el tope de una petición y sobra para 192 px.


def validar(foto) -> str:
    """La foto tal como se guarda. Solo JPEG: lo que se devuelve a la app no puede ser otra cosa."""
    if isinstance(foto, str) and foto.startswith(PREFIJO) and len(foto) <= MAXIMO:
        try:
            if base64.b64decode(foto[len(PREFIJO):], validate=True).startswith(b"\xff\xd8\xff"):
                return foto
        except binascii.Error:
            pass
    raise ErrorCuenta("La foto no vale. Prueba con otra imagen.", 400)


def leer(supabase: Supabase, token: str) -> str | None:
    """None si no hay foto o si todavía no se ha aplicado la migración: la cuenta se ve igual."""
    try:
        filas = supabase.leer("perfiles", token, select="foto")
    except ErrorCuenta as error:
        if error.estado == 503:
            return None
        raise
    try:
        return validar(filas[0]["foto"]) if filas else None
    except (ErrorCuenta, KeyError, TypeError):
        return None


def guardar(supabase: Supabase, token: str, foto) -> None:
    """Con None se quita."""
    if foto is None:
        supabase.borrar("perfiles", token, foto="not.is.null")  # Las reglas por fila: solo la propia.
    else:
        supabase.poner("perfiles", token, {"foto": validar(foto)})
