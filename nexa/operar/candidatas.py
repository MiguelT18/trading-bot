"""Qué posiciones quiere cada candidata (ninguna está aprobada)."""

from typing import NamedTuple


class Objetivo(NamedTuple):
    cuenta: str
    simbolo: str
    cantidad: float  # Con signo: la posición que debe quedar.
    pareja: str


def financiacion(
    cuentas: dict, saldo: float, posiciones: dict, precios: dict, riesgo: dict, distancia: float, coste: float,
    desbalance: float,
) -> list[Objetivo]:
    """E10.1: contado comprado y perpetuo vendido por la misma cantidad en cada moneda.

    El tamaño sale del riesgo por operación (`distancia` es la supuesta sin stop), no de la mitad del capital de las
    pruebas. No toca una pareja equilibrada que siga dentro del máximo.
    """
    simbolos = cuentas["contado"].simbolos
    objetivos = []
    for simbolo in simbolos:
        precio = precios["contado", simbolo]
        largo = posiciones.get(("contado", simbolo), 0.0)
        corto = posiciones.get(("futuros", simbolo), 0.0)
        mayor = max(largo * precio, -corto * precios["futuros", simbolo])
        if (largo > 0 > corto and abs(largo + corto) / ((largo - corto) / 2) <= desbalance
                and mayor * (distancia + coste) <= saldo * riesgo["perdida_maxima_pct"] / 100):
            continue
        nominal = min(saldo * riesgo["riesgo_por_operacion_pct"] / 100 / (distancia + coste),
                      saldo / (2 * len(simbolos)))  # Sin apalancamiento.
        cantidad = cuentas["contado"].redondear(simbolo, nominal / precio, precio)
        cantidad = cuentas["futuros"].redondear(simbolo, cantidad, precios["futuros", simbolo]) if cantidad else 0.0
        if cantidad:
            pareja = f"financiacion:{simbolo}"
            objetivos += [Objetivo("contado", simbolo, cantidad, pareja),
                          Objetivo("futuros", simbolo, -cantidad, pareja)]
    return objetivos
