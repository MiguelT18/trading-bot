"""Lo que se guarda de cada persona: sus preguntas al chat y las operaciones que decide apuntar (E12.1)."""

import math
import uuid
from datetime import UTC, datetime

from nexa.cuenta import perfil
from nexa.cuenta.sesiones import Sesion
from nexa.cuenta.supabase import ErrorCuenta, Supabase

MOTIVO_MAXIMO = 500
MAXIMO_FILAS = 1000  # Las que entran en el perfil; las más recientes.


def _numero(valor, nombre: str) -> float:
    if isinstance(valor, bool) or not isinstance(valor, int | float) or not 0 < valor < 1e12 or math.isnan(valor):
        raise ErrorCuenta(f"El campo «{nombre}» debe ser un número mayor que 0.", 400)
    return float(valor)


def _id(valor) -> str:
    try:
        return str(uuid.UUID(valor))
    except (ValueError, TypeError, AttributeError):
        raise ErrorCuenta("Falta la operación.", 400) from None


def leer_operacion(datos: dict, mercados, temporalidades) -> dict:
    """Valida lo que manda la app al guardar una operación."""
    permitidos = {"mercado", "temporalidad", "entrada", "stop", "objetivo", "lote", "motivo"}
    if set(datos) - permitidos:
        raise ErrorCuenta("Campo no permitido.", 400)
    mercado, temporalidad = datos.get("mercado"), datos.get("temporalidad")
    if not isinstance(mercado, str) or mercado not in mercados:
        raise ErrorCuenta("Mercado desconocido.", 400)
    if temporalidad not in temporalidades:
        raise ErrorCuenta("Temporalidad desconocida.", 400)
    entrada, stop = _numero(datos.get("entrada"), "entrada"), _numero(datos.get("stop"), "stop")
    objetivo = datos.get("objetivo")
    objetivo = None if objetivo is None else _numero(objetivo, "objetivo")
    if entrada == stop:
        raise ErrorCuenta("El stop no puede ser igual a la entrada.", 400)
    motivo = datos.get("motivo", "")
    if not isinstance(motivo, str) or len(motivo.strip()) > MOTIVO_MAXIMO:
        raise ErrorCuenta(f"El motivo no puede pasar de {MOTIVO_MAXIMO} caracteres.", 400)
    lote = datos.get("lote")
    return {
        "mercado": mercado, "temporalidad": temporalidad, "direccion": "compra" if stop < entrada else "venta",
        "entrada": entrada, "stop": stop, "objetivo": objetivo,
        "lote": None if lote is None else _numero(lote, "lote"), "motivo": motivo.strip(),
    }


class Registro:
    def __init__(self, supabase: Supabase):
        self.supabase = supabase

    def guardar_chat(self, sesion: Sesion, fila: dict) -> None:
        self.supabase.insertar("chats", sesion.token, fila)

    def operaciones(self, sesion: Sesion) -> list[dict]:
        return self.supabase.leer(
            "operaciones", sesion.token, select="*", order="creada.desc", limit=MAXIMO_FILAS
        )

    def guardar_operacion(self, sesion: Sesion, operacion: dict) -> None:
        self.supabase.insertar("operaciones", sesion.token, operacion)

    def cerrar(self, sesion: Sesion, identificador, salida) -> dict:
        """Anota la salida y el resultado en R (veces lo arriesgado), antes de costes."""
        identificador, salida = _id(identificador), _numero(salida, "salida")
        filas = self.supabase.leer("operaciones", sesion.token, select="*", id=f"eq.{identificador}")
        if not filas:
            raise ErrorCuenta("Esa operación no existe.", 404)
        operacion = filas[0]
        r = (salida - operacion["entrada"]) / (operacion["entrada"] - operacion["stop"])
        cambios = {"salida": salida, "cerrada": datetime.now(UTC).isoformat(), "resultado_r": round(r, 4)}
        self.supabase.cambiar("operaciones", sesion.token, cambios, id=f"eq.{identificador}")
        return {**operacion, **cambios}

    def borrar_operacion(self, sesion: Sesion, identificador) -> None:
        self.supabase.borrar("operaciones", sesion.token, id=f"eq.{_id(identificador)}")

    def borrar_todo(self, sesion: Sesion) -> None:
        for tabla in ("chats", "operaciones"):
            self.supabase.borrar(tabla, sesion.token, id="not.is.null")  # Las reglas por fila lo limitan a lo suyo.

    def perfil(self, sesion: Sesion) -> dict:
        preguntas = self.supabase.leer(
            "chats", sesion.token, select="mercado", order="momento.desc", limit=MAXIMO_FILAS
        )
        return perfil.calcular(self.operaciones(sesion), preguntas)
