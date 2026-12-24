"""Lo que el navegador puede pedirle al chat, con límites de tamaño. Todo lo demás se rechaza (E7.4)."""

import json
import math
import uuid
from dataclasses import dataclass

CUERPO_MAXIMO = 32_768  # Bytes de toda la petición.
PREGUNTA_MAXIMA = 500  # Caracteres.
HISTORIAL_MENSAJES = 8
HISTORIAL_TEXTO = 1500  # Por mensaje.
HISTORIAL_TOTAL = 6000
CAMPOS = {"mercado", "temporalidad", "pregunta", "historial", "operacion", "modelo", "dibujos", "riesgo", "conversacion", "cita"}
CITA_MAXIMA = 300  # Del mensaje al que se responde.
CAMPOS_OPERACION = {"entrada", "stop", "objetivo", "lote"}  # Nunca el saldo ni nada de la cuenta.
ROLES = ("usuario", "nexa")
RIESGOS = ("conservador", "prudente", "agresivo")  # El que se elige en «Ajustes».
DIBUJOS_MAXIMOS = 10  # Los del trader que se envían.
PUNTOS_DE = {"horizontal": 1, "tendencia": 2, "zona": 2}


@dataclass(frozen=True)
class Pregunta:
    mercado: str
    temporalidad: str
    pregunta: str
    historial: list[dict]
    operacion: dict | None
    modelo: str | None = None  # None: automático. El servidor comprueba que sea uno de config.yaml.
    dibujos: tuple[dict, ...] = ()  # Los que el trader ha puesto en el gráfico.
    riesgo: str = RIESGOS[0]
    conversacion: str | None = None
    cita: str = ""


def _texto(valor, nombre: str, maximo: int, vacio: bool = False) -> str:
    if not isinstance(valor, str):
        raise ValueError(f"El campo «{nombre}» debe ser un texto.")  # noqa: TRY004  Toda la API valida con ValueError.
    valor = valor.strip()
    if not valor and not vacio:
        raise ValueError(f"El campo «{nombre}» está vacío.")
    if len(valor) > maximo:
        raise ValueError(f"El campo «{nombre}» pasa de {maximo} caracteres.")
    return valor


def _numero(valor, nombre: str) -> float:
    # El tope va antes de isfinite, que falla con enteros enormes.
    if isinstance(valor, bool) or not isinstance(valor, int | float) or not 0 < valor < 1e15 or not math.isfinite(valor):
        raise ValueError(f"El campo «{nombre}» debe ser un número mayor que 0.")
    return float(valor)


def _dibujo(crudo) -> dict:
    mal = ValueError("Cada dibujo lleva «tipo» (horizontal, tendencia o zona) y sus «puntos», con hora y precio.")
    if not isinstance(crudo, dict) or set(crudo) != {"tipo", "puntos"} or not isinstance(crudo["tipo"], str) or crudo["tipo"] not in PUNTOS_DE:
        raise mal
    puntos = crudo["puntos"]
    if not isinstance(puntos, list) or len(puntos) != PUNTOS_DE[crudo["tipo"]]:
        raise mal
    if not all(isinstance(p, dict) and set(p) == {"hora", "precio"} for p in puntos):
        raise mal
    limpios = [{"hora": _numero(p["hora"], "hora"), "precio": _numero(p["precio"], "precio")} for p in puntos]
    if any(p["hora"] > 4_102_444_800 for p in limpios):  # Año 2100: más allá no es una hora.
        raise mal
    return {"tipo": crudo["tipo"], "puntos": [{"hora": int(p["hora"]), "precio": p["precio"]} for p in limpios]}


def leer(cuerpo: bytes, mercados, temporalidades) -> Pregunta:
    """Valida el JSON de la petición; lanza ValueError con un mensaje para el usuario."""
    try:
        datos = json.loads(cuerpo)
    except ValueError:
        raise ValueError("El cuerpo no es JSON.") from None
    if not isinstance(datos, dict):
        raise ValueError("El cuerpo debe ser un objeto JSON.")  # noqa: TRY004
    if extra := sorted(set(datos) - CAMPOS):
        raise ValueError(f"Campo no permitido: «{extra[0]}».")
    mercado = _texto(datos.get("mercado"), "mercado", 60)
    if mercado not in mercados:
        raise ValueError("Mercado desconocido.")
    temporalidad = _texto(datos.get("temporalidad"), "temporalidad", 10)
    if temporalidad not in temporalidades:
        raise ValueError("Temporalidad desconocida.")
    pregunta = _texto(datos.get("pregunta"), "pregunta", PREGUNTA_MAXIMA)

    crudo = datos.get("historial", [])
    if not isinstance(crudo, list) or len(crudo) > HISTORIAL_MENSAJES:
        raise ValueError(f"El historial debe ser una lista de {HISTORIAL_MENSAJES} mensajes como mucho.")
    historial = []
    for mensaje in crudo:
        if not isinstance(mensaje, dict) or set(mensaje) != {"rol", "texto"} or mensaje["rol"] not in ROLES:
            raise ValueError("Cada mensaje del historial lleva «rol» (usuario o nexa) y «texto».")
        historial.append({"rol": mensaje["rol"], "texto": _texto(mensaje["texto"], "historial", HISTORIAL_TEXTO)})
    if sum(len(m["texto"]) for m in historial) > HISTORIAL_TOTAL:
        raise ValueError("El historial es demasiado largo.")

    operacion = datos.get("operacion")
    if operacion is not None:
        if not isinstance(operacion, dict) or (extra := sorted(set(operacion) - CAMPOS_OPERACION)):
            raise ValueError(f"Campo no permitido en la operación: «{extra[0] if isinstance(operacion, dict) else ''}».")
        if "entrada" not in operacion or "stop" not in operacion:
            raise ValueError("La operación necesita «entrada» y «stop».")
        operacion = {k: _numero(v, k) for k, v in operacion.items() if v is not None}
    modelo = datos.get("modelo")
    if modelo is not None:
        modelo = _texto(modelo, "modelo", 100)
    dibujos = datos.get("dibujos", [])
    if not isinstance(dibujos, list) or len(dibujos) > DIBUJOS_MAXIMOS:
        raise ValueError(f"«dibujos» debe ser una lista de {DIBUJOS_MAXIMOS} como mucho.")
    riesgo = datos.get("riesgo", RIESGOS[0])
    if riesgo not in RIESGOS:
        raise ValueError("«riesgo» debe ser conservador, prudente o agresivo.")
    conversacion = datos.get("conversacion")
    if conversacion is not None:
        try:
            conversacion = str(uuid.UUID(conversacion))
        except (ValueError, TypeError, AttributeError):
            raise ValueError("«conversacion» no vale.") from None
    cita = _texto(datos.get("cita", ""), "cita", CITA_MAXIMA, vacio=True)
    return Pregunta(
        mercado, temporalidad, pregunta, historial, operacion, modelo, tuple(map(_dibujo, dibujos)), riesgo,
        conversacion, cita,
    )
