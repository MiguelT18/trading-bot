"""Ficha de riesgo de una operación que propone el usuario: cuánto arriesga y cuánto le cuesta."""

import math

from nexa.laboratorio.simulador import Costes, costes_de_mt5, validar_lote

RIESGO_DIARIO = 0.01  # Del saldo al empezar el día (DEC-019).
HOLGURA = 1e-9  # USD: una pérdida justo en el límite no lo supera por el redondeo binario.


def _costes(config: dict, indice: str) -> Costes:
    if indice not in config["mt5"]["simbolos"]:
        raise ValueError(f"Faltan los datos de MT5 de {indice}: todavía no puedo calcular.")
    return costes_de_mt5(config, [indice])[indice]


def _lote_maximo(perdida_por_lote: float, limite: float, costes: Costes) -> float | None:
    """Mayor lote válido cuya pérdida no pasa del límite; None si ni el mínimo cabe."""
    lote = min(limite / perdida_por_lote, costes.lote_maximo)
    if lote < costes.lote_minimo - 1e-9:
        return None
    pasos = math.floor((lote - costes.lote_minimo) / costes.lote_paso + 1e-9)
    return round(costes.lote_minimo + pasos * costes.lote_paso, 2)


def calcular(
    config: dict,
    indice: str,
    entrada: float,
    stop: float,
    objetivo: float | None = None,
    lote: float | None = None,
    saldo: float | None = None,
) -> dict:
    """Importes en USD. Compra si el stop está por debajo de la entrada; venta si está por encima."""
    costes = _costes(config, indice)
    lote = costes.lote_minimo if lote is None else lote
    for nombre, valor in (("entrada", entrada), ("stop", stop), ("lote", lote),
                          ("objetivo", objetivo), ("saldo", saldo)):
        if valor is not None and not (math.isfinite(valor) and valor > 0):
            raise ValueError(f"El campo «{nombre}» debe ser un número mayor que 0.")
    if stop == entrada:
        raise ValueError("El stop no puede estar en el precio de entrada.")
    direccion = "compra" if stop < entrada else "venta"
    if objetivo is not None and (objetivo - entrada) * (entrada - stop) <= 0:
        raise ValueError("El objetivo debe estar al otro lado de la entrada respecto al stop.")
    validar_lote(lote, costes)

    por_unidad = costes.contrato * lote
    spread = costes.spread * por_unidad
    distancia = abs(entrada - stop)
    perdida = distancia * por_unidad + spread
    ganancia = None if objetivo is None else abs(objetivo - entrada) * por_unidad - spread

    limite_operacion = config["riesgo"]["perdida_maxima_stop"]
    limite_diario = None if saldo is None else saldo * RIESGO_DIARIO
    limite = limite_operacion if limite_diario is None else min(limite_operacion, limite_diario)

    swap = costes.swap_anual / 365 * entrada * por_unidad
    if not all(math.isfinite(x) for x in (perdida, ganancia or 0.0, swap)):
        raise ValueError("Los números son demasiado grandes para calcular.")

    avisos = []
    if perdida > limite_operacion + HOLGURA:
        avisos.append(f"Pasa del máximo por operación ({limite_operacion:.2f} USD).")
    if limite_diario is not None and perdida > limite_diario + HOLGURA:
        avisos.append(f"Pasa del 1 % de tu saldo para todo el día ({limite_diario:.2f} USD).")
    if distancia < costes.distancia_minima:
        avisos.append(f"El stop está a menos de {costes.distancia_minima:.3f}: MT5 lo rechaza.")
    if objetivo is not None and abs(objetivo - entrada) < costes.distancia_minima:
        avisos.append(f"El objetivo está a menos de {costes.distancia_minima:.3f}: MT5 lo rechaza.")
    if (indice.startswith("BOOM") and direccion == "venta") or (
        indice.startswith("CRASH") and direccion == "compra"
    ):
        avisos.append("Los spikes de este índice van en contra de tu operación.")
    avisos.append("Un spike o un hueco puede saltarse el stop: puedes perder más de lo calculado.")

    return {
        "direccion": direccion,
        "lote": lote,
        "lote_minimo": costes.lote_minimo,
        "lote_maximo_permitido": _lote_maximo(
            (distancia + costes.spread) * costes.contrato, limite, costes
        ),
        "perdida": round(perdida, 2),
        "ganancia": None if ganancia is None else round(ganancia, 2),
        "relacion": None if ganancia is None else round(ganancia / perdida, 2),
        "spread": round(spread, 2),
        "swap_noche": round(swap, 2),
        "limite": round(limite, 2),
        "avisos": avisos,
    }
