"""Ficha de riesgo de una operación que propone el usuario: cuánto arriesga y cuánto le cuesta."""

import math

from nexa.riesgo.reglas import HOLGURA, lote_maximo, riesgo_usd

# Avisos propios de un mercado (`aviso` en config.yaml).
AVISOS = {"sin_ventaja": "En las pruebas de Nexa, Boom y Crash no dieron ventaja después de los costes."}


def datos_de(config: dict, mercado: str) -> dict:
    datos = config["mercados"].get(mercado)
    if datos is None:
        raise ValueError(f"Faltan los datos de MT5 de {mercado}: todavía no puedo calcular.")
    return datos


def _lote_maximo(perdida_por_lote: float, limite: float, datos: dict) -> float | None:
    """Lote máximo del mercado, en múltiplos del lote mínimo (supuesto)."""
    minimo = datos["lote_minimo"]
    return lote_maximo(perdida_por_lote, limite, minimo, minimo, datos["lote_maximo"])


def lote_por_riesgo(
    config: dict, datos: dict, perdida_por_lote: float, saldo: float, pct: float | None = None
) -> tuple[float | None, float]:
    """Lote que arriesga `pct` % del saldo actual (DEC-060) y los USD que se arriesgan como mucho.

    Nunca se redondea hacia arriba: el lote es None si ni el mínimo cabe.
    """
    riesgo = riesgo_usd(config["riesgo"], saldo, pct)
    return _lote_maximo(perdida_por_lote, riesgo + HOLGURA, datos), riesgo


def _pct(valor: float) -> str:
    return f"{valor:g}".replace(".", ",")


def _avisos_de_limites(reglas: dict, mercado: str, perdida: float, saldo: float) -> list[str]:
    """Límites de DEC-061 sobre el saldo actual. La ficha no sabe qué hay abierto ni lo perdido hoy."""
    avisos = []
    for clave, texto in (("perdida_maxima_pct", "Pasa del máximo por operación"),
                         ("perdida_diaria_pct", "Pasa de la pérdida máxima de todo un día")):
        limite = saldo * reglas[clave] / 100
        if perdida > limite + HOLGURA:
            avisos.append(f"{texto}: {_pct(reglas[clave])} % de tu saldo ({limite:.2f} USD).")
    abierto = reglas["riesgo_abierto_pct"]
    texto = (f"Sumando lo que ya tengas abierto, no arriesgues más de {saldo * abierto / 100:.2f} USD "
             f"({_pct(abierto)} % del saldo).")
    junto = reglas["riesgo_correlacionado_pct"]
    for grupo in reglas["correlacionados"]:
        if mercado in grupo:
            texto += f" Entre {' y '.join(grupo)}, {saldo * junto / 100:.2f} USD ({_pct(junto)} %)."
    return avisos + [texto]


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

    relacion = None if ganancia is None else ganancia / perdida
    if not all(math.isfinite(x) for x in (perdida, ganancia or 0.0, relacion or 0.0, swap)):
        raise ValueError("Los números son demasiado grandes para calcular.")

    perdida_por_lote = (distancia + datos["spread"]) * datos["contrato"] * cambio
    limite = lote_riesgo = riesgo = None
    if saldo is None:
        if riesgo_pct is not None:
            raise ValueError("Para calcular el lote por riesgo escribe tu saldo.")
        avisos = ["Escribe tu saldo para ver los límites de riesgo: son un % de él."]
    else:
        reglas = config["riesgo"]
        limite = saldo * reglas["perdida_maxima_pct"] / 100
        lote_riesgo, riesgo = lote_por_riesgo(config, datos, perdida_por_lote, saldo, riesgo_pct)
        avisos = _avisos_de_limites(reglas, mercado, perdida, saldo)
    if aviso := datos.get("aviso"):
        avisos.append(AVISOS[aviso])
    avisos.append("Un hueco o un movimiento brusco puede saltarse el stop: puedes perder más de lo calculado.")

    return {
        "direccion": "compra" if compra else "venta",
        "lote": lote,
        "lote_minimo": minimo,
        "lote_maximo_permitido": None if limite is None else _lote_maximo(perdida_por_lote, limite + HOLGURA, datos),
        "lote_por_riesgo": lote_riesgo,
        "riesgo_usd": None if riesgo is None else round(riesgo, 2),
        "perdida": round(perdida, 2),
        "ganancia": None if ganancia is None else round(ganancia, 2),
        "relacion": None if relacion is None else round(relacion, 2),
        "spread": round(spread, 2),
        "swap_noche": round(swap, 2),
        "limite": None if limite is None else round(limite, 2),
        "avisos": avisos,
    }
