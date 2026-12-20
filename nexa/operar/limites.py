"""Límites de DEC-061 aplicados a cada orden antes de enviarla."""

from typing import NamedTuple

from nexa.riesgo.reglas import HOLGURA


class Posicion(NamedTuple):
    cuenta: str
    simbolo: str
    cantidad: float  # Con signo.
    precio: float
    distancia: float  # Hasta el stop, o la supuesta sin stop; fracción del precio.
    pareja: str = ""  # Las dos patas de una cobertura comparten nombre y cuentan una vez.


def riesgos(libro: list[Posicion], coste: float) -> dict:
    """USD en riesgo por unidad (posición o pareja cubierta): el de la pata mayor."""
    unidades: dict = {}
    for p in libro:
        clave = p.pareja or f"{p.cuenta}:{p.simbolo}"
        riesgo = abs(p.cantidad) * p.precio * (p.distancia + coste)
        if riesgo > unidades.get(clave, (0.0, ""))[0]:
            unidades[clave] = (riesgo, p.simbolo)
    return unidades


def reduce(antes: float, despues: float) -> bool:
    """La orden deja menos posición sin cambiar de lado."""
    return abs(despues) < abs(antes) and despues * antes >= 0


def motivo_rechazo(
    reglas: dict, libro: list[Posicion], tocada: Posicion, antes: float, saldo: float, saldo_del_dia: float, coste: float
) -> str | None:
    """`libro` son las demás posiciones de la misma casa (Binance o IBKR); `tocada`, cómo quedaría la de la orden.

    `saldo_del_dia` es el saldo al empezar el día UTC. Una orden que reduce nunca se rechaza.
    """
    if reduce(antes, tocada.cantidad):
        return None
    if saldo <= saldo_del_dia * (1 - reglas["perdida_diaria_pct"] / 100) + HOLGURA:
        return "perdida_diaria"
    unidades = riesgos([*libro, tocada], coste)
    propia = unidades.get(tocada.pareja or f"{tocada.cuenta}:{tocada.simbolo}", (0.0, ""))[0]
    if propia > saldo * reglas["perdida_maxima_pct"] / 100 + HOLGURA:
        return "riesgo_por_posicion"
    if sum(r for r, _ in unidades.values()) > saldo * reglas["riesgo_abierto_pct"] / 100 + HOLGURA:
        return "riesgo_abierto"
    for grupo in reglas["correlacionados"]:  # En config van como BTCUSD; en Binance son BTCUSDT.
        juntos = [r for r, s in unidades.values() if s.removesuffix("T") in grupo]
        if tocada.simbolo.removesuffix("T") in grupo and sum(juntos) > (
            saldo * reglas["riesgo_correlacionado_pct"] / 100 + HOLGURA
        ):
            return "riesgo_correlacionado"
    return None
