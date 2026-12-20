"""Ficha de riesgo de una operación que propone el usuario: cuánto arriesga y cuánto le cuesta."""

import math

RIESGO_DIARIO = 0.01  # Del saldo al empezar el día (DEC-019).
HOLGURA = 1e-9  # USD: una pérdida justo en el límite no lo supera por el redondeo binario.
RIESGO_PCT = (0.5, 1.0)  # Mínimo y máximo por operación, en % del saldo actual (DEC-059).


def datos_de(config: dict, mercado: str) -> dict:
    datos = config["mercados"].get(mercado)
    if datos is None:
        raise ValueError(f"Faltan los datos de MT5 de {mercado}: todavía no puedo calcular.")
    return datos


def _lote_maximo(perdida_por_lote: float, limite: float, datos: dict) -> float | None:
    """Mayor múltiplo del lote mínimo (supuesto) cuya pérdida no pasa del límite; None si ni el mínimo cabe."""
    minimo = datos["lote_minimo"]
    pasos = math.floor(min(limite / perdida_por_lote, datos["lote_maximo"]) / minimo + 1e-9)
    return round(pasos * minimo, 2) if pasos >= 1 else None


def lote_por_riesgo(
    config: dict, datos: dict, perdida_por_lote: float, saldo: float, pct: float | None = None
) -> tuple[float | None, float]:
    """Lote que arriesga `pct` % del saldo actual (DEC-059) y los USD que se arriesgan como mucho.

    Nunca se redondea hacia arriba: el lote es None si ni el mínimo cabe.
    """
    pct = config["riesgo"]["riesgo_por_operacion_pct"] if pct is None else pct
    if not RIESGO_PCT[0] <= pct <= RIESGO_PCT[1]:
        raise ValueError(f"El riesgo por operación va de {RIESGO_PCT[0]} a {RIESGO_PCT[1]:.0f} % del saldo.")
    # La pérdida diaria máxima no crece con el saldo.
    riesgo = min(saldo * pct / 100, config["riesgo"]["perdida_diaria"])
    return _lote_maximo(perdida_por_lote, riesgo + HOLGURA, datos), riesgo


def _swap_por_noche(datos: dict, compra: bool, entrada: float, unidades: float) -> float:
    """Lo que se paga por noche en la moneda del mercado; negativo si se cobra."""
    swap = datos["swap_largo" if compra else "swap_corto"]
    if punto := datos.get("punto"):
        return -swap * punto * unidades
    return -swap / 100 / 360 * entrada * unidades


def calcular(
    config: dict,
    mercado: str,
    entrada: float,
    stop: float,
    objetivo: float | None = None,
    lote: float | None = None,
    saldo: float | None = None,
    cambio: float = 1.0,
    riesgo_pct: float | None = None,
) -> dict:
    """Importes en USD. Compra si el stop está por debajo de la entrada; venta si está por encima.

    `cambio`: USD que vale una unidad de la moneda en la que cotiza el mercado.
    """
    datos = datos_de(config, mercado)
    minimo, maximo = datos["lote_minimo"], datos["lote_maximo"]
    lote = minimo if lote is None else lote
    for nombre, valor in (("entrada", entrada), ("stop", stop), ("lote", lote),
                          ("objetivo", objetivo), ("saldo", saldo)):
        if valor is not None and not (math.isfinite(valor) and valor > 0):
            raise ValueError(f"El campo «{nombre}» debe ser un número mayor que 0.")
    if stop == entrada:
        raise ValueError("El stop no puede estar en el precio de entrada.")
    compra = stop < entrada
    if objetivo is not None and (objetivo - entrada) * (entrada - stop) <= 0:
        raise ValueError("El objetivo debe estar al otro lado de la entrada respecto al stop.")
    if not minimo <= lote <= maximo or abs(lote / minimo - round(lote / minimo)) > 1e-6:
        raise ValueError(f"Lote {lote} no válido: entre {minimo} y {maximo}, de {minimo} en {minimo}.")

    unidades = datos["contrato"] * lote
    spread = datos["spread"] * unidades * cambio
    distancia = abs(entrada - stop)
    perdida = distancia * unidades * cambio + spread
    ganancia = None if objetivo is None else abs(objetivo - entrada) * unidades * cambio - spread
    swap = _swap_por_noche(datos, compra, entrada, unidades) * cambio

    limite_operacion = config["riesgo"]["perdida_maxima_stop"]
    limite_diario = None if saldo is None else saldo * RIESGO_DIARIO
    limite = limite_operacion if limite_diario is None else min(limite_operacion, limite_diario)

    relacion = None if ganancia is None else ganancia / perdida
    if not all(math.isfinite(x) for x in (perdida, ganancia or 0.0, relacion or 0.0, swap)):
        raise ValueError("Los números son demasiado grandes para calcular.")

    perdida_por_lote = (distancia + datos["spread"]) * datos["contrato"] * cambio
    lote_riesgo = riesgo_usd = None
    if riesgo_pct is not None:
        if saldo is None:
            raise ValueError("Para calcular el lote por riesgo escribe tu saldo.")
        lote_riesgo, riesgo_usd = lote_por_riesgo(config, datos, perdida_por_lote, saldo, riesgo_pct)

    avisos = []
    if perdida > limite_operacion + HOLGURA:
        avisos.append(f"Pasa del máximo por operación ({limite_operacion:.2f} USD).")
    if limite_diario is not None and perdida > limite_diario + HOLGURA:
        avisos.append(f"Pasa del 1 % de tu saldo para todo el día ({limite_diario:.2f} USD).")
    if riesgo_usd is not None and riesgo_usd > limite_operacion + HOLGURA:
        avisos.append(f"Con ese riesgo pasas del máximo por operación ({limite_operacion:.2f} USD).")
    avisos.append("Un hueco o un movimiento brusco puede saltarse el stop: puedes perder más de lo calculado.")

    return {
        "direccion": "compra" if compra else "venta",
        "lote": lote,
        "lote_minimo": minimo,
        "lote_maximo_permitido": _lote_maximo(perdida_por_lote, limite, datos),
        "lote_por_riesgo": lote_riesgo,
        "riesgo_usd": None if riesgo_usd is None else round(riesgo_usd, 2),
        "perdida": round(perdida, 2),
        "ganancia": None if ganancia is None else round(ganancia, 2),
        "relacion": None if relacion is None else round(relacion, 2),
        "spread": round(spread, 2),
        "swap_noche": round(swap, 2),
        "limite": round(limite, 2),
        "avisos": avisos,
    }
