"""Seguimiento de tendencia en varios mercados (E9.1): regla publicada, con costes y contra signos al azar."""

from datetime import date, timedelta
from pathlib import Path
from typing import NamedTuple

import numpy as np

from nexa.mercado import diarios

MESES = 12
VELAS_VOLATILIDAD = 60
DIAS_SIN_PRECIO = 10
ANIO_BURSATIL = 252
SEMILLA = 1
SERIES_AZAR = 1000


class Mercados(NamedTuple):
    nombres: list[str]
    dias: list[date]  # De lunes a viernes.
    precios: np.ndarray  # días × mercados; NaN antes del primer dato.
    ultimo: np.ndarray  # Fecha (ordinal) del último dato conocido cada día; 0 antes del primero.


class Costes(NamedTuple):
    spread: np.ndarray  # Fracción del precio (ida y vuelta).
    swap_largo: np.ndarray  # Fracción del valor por noche; negativo es coste.
    swap_corto: np.ndarray


class Mes(NamedTuple):
    inicio: int  # Día en que se decide y se opera.
    fin: int  # Último día que se mantiene.
    pesos: np.ndarray  # Con signo, sobre el capital.


class Curva(NamedTuple):
    dias: list[date]
    capital: np.ndarray  # carteras × días; empieza en 1, antes de pagar el primer spread.
    aportacion: np.ndarray  # Suma de resultados mensuales de la primera cartera por mercado.


def alinear(series: dict[str, diarios.Serie], fin: date) -> Mercados:
    """Cada día hábil vale el último cierre conocido."""
    primero = min(serie[0][0] for serie in series.values())
    dias = [
        d for i in range((fin - primero).days + 1) if (d := primero + timedelta(i)).weekday() < 5
    ]
    precios = np.full((len(dias), len(series)), np.nan)
    ultimo = np.zeros((len(dias), len(series)), dtype=int)
    for j, serie in enumerate(series.values()):
        k = -1
        for i, dia in enumerate(dias):
            while k + 1 < len(serie) and serie[k + 1][0] <= dia:
                k += 1
            if k >= 0:
                precios[i, j], ultimo[i, j] = serie[k][1], serie[k][0].toordinal()
    return Mercados(list(series), dias, precios, ultimo)


def costes(mercados: Mercados, especificacion: dict) -> Costes:
    """Spread y swaps como fracción. Lo que viene en precio o puntos se divide por el último cierre."""
    filas = []
    for j, nombre in enumerate(mercados.nombres):
        datos = especificacion[nombre]
        referencia = mercados.precios[-1, j]
        if "punto" in datos:
            largo, corto = (datos[c] * datos["punto"] / referencia for c in ("swap_largo", "swap_corto"))
        else:
            largo, corto = (datos[c] / 100 / 360 for c in ("swap_largo", "swap_corto"))
        filas.append((datos["spread"] / referencia, largo, corto))
    return Costes(*(np.array(c) for c in zip(*filas, strict=True)))


def fines_de_mes(dias: list[date]) -> list[int]:
    """Último día hábil de cada mes. El mes del último dato cuenta solo si ya terminó."""
    siguiente = dias[-1] + timedelta(1)
    while siguiente.weekday() >= 5:
        siguiente += timedelta(1)
    return [
        i for i, d in enumerate(dias)
        if d.month != (dias[i + 1] if i + 1 < len(dias) else siguiente).month
    ]


def pesos_del_mes(
    mercados: Mercados, i: int, anterior: int, objetivo: float, maximo: float
) -> tuple[np.ndarray, int]:
    """Pesos al cierre del día `i`; `anterior` es el fin de mes de 12 meses antes. Solo mira hasta `i`."""
    n = len(mercados.nombres)
    pesos = np.zeros(n)
    if i < VELAS_VOLATILIDAD:
        return pesos, 0
    ventana = mercados.precios[i - VELAS_VOLATILIDAD : i + 1]
    rendimientos = ventana[1:] / ventana[:-1] - 1
    volatilidad = np.std(rendimientos, axis=0, ddof=1) * np.sqrt(ANIO_BURSATIL)
    reciente = mercados.dias[i].toordinal() - mercados.ultimo[i] <= DIAS_SIN_PRECIO
    entra = (
        np.isfinite(mercados.precios[anterior])
        & np.isfinite(rendimientos).all(axis=0)
        & (np.nan_to_num(volatilidad) > 0)
        & reciente
    )
    indices = np.flatnonzero(entra)
    if not len(indices):
        return pesos, 0
    signo = np.sign(mercados.precios[i, indices] - mercados.precios[anterior, indices])
    base = signo / volatilidad[indices]
    covarianza = np.atleast_2d(np.cov(rendimientos[:, indices], rowvar=False)) * ANIO_BURSATIL
    prevista = float(np.sqrt(max(base @ covarianza @ base, 0.0)))
    if prevista > 0:
        pesos[indices] = base * objetivo / prevista
        bruto = np.abs(pesos).sum()
        if bruto > maximo:
            pesos *= maximo / bruto
    return pesos, len(indices)


def decidir(mercados: Mercados, objetivo: float, maximo: float) -> list[Mes]:
    """La regla mes a mes. Empieza en el primer mes con algún mercado."""
    fines = fines_de_mes(mercados.dias)
    meses: list[Mes] = []
    for k in range(MESES, len(fines)):
        i = fines[k]
        if i == len(mercados.dias) - 1:
            break
        pesos, entran = pesos_del_mes(mercados, i, fines[k - MESES], objetivo, maximo)
        if not meses and not entran:
            continue
        fin = fines[k + 1] if k + 1 < len(fines) else len(mercados.dias) - 1
        meses.append(Mes(i, fin, pesos))
    return meses


def simular(mercados: Mercados, meses: list[Mes], pesos: np.ndarray, gastos: Costes) -> Curva:
    """Capital diario de varias carteras a la vez. `pesos`: carteras × meses × mercados."""
    primero, ultimo = meses[0].inicio, meses[-1].fin
    carteras = len(pesos)
    capital = np.ones((carteras, ultimo - primero + 2))
    nominal = np.zeros((carteras, len(mercados.nombres)))  # Valor de lo que se tiene, al precio de hoy.
    aportacion = np.zeros(len(mercados.nombres))
    actual = np.ones(carteras)
    ordinales = np.array([d.toordinal() for d in mercados.dias])
    for m, mes in enumerate(meses):
        w = pesos[:, m]
        nuevo = w * actual[:, None]
        pagado = np.abs(nuevo - nominal) * gastos.spread / 2
        tramo = mercados.precios[mes.inicio : mes.fin + 1]
        relativo = np.nan_to_num(tramo / tramo[0])  # NaN solo donde el peso es 0.
        precio = np.nan_to_num(relativo[1:] - 1)
        precio[:, ~np.isfinite(tramo[0])] = 0
        noches = np.diff(ordinales[mes.inicio : mes.fin + 1])[:, None]
        base = np.cumsum(relativo[:-1] * noches, axis=0)
        largo, corto = base * gastos.swap_largo, base * gastos.swap_corto
        resultado = w @ precio.T + np.maximum(w, 0) @ largo.T + np.maximum(-w, 0) @ corto.T
        columnas = slice(mes.inicio - primero + 2, mes.fin - primero + 2)
        capital[:, mes.inicio - primero + 1] = actual - pagado.sum(axis=1)
        capital[:, columnas] = actual[:, None] * (1 + resultado) - pagado.sum(axis=1)[:, None]
        aportacion += (
            w[0] * precio[-1]
            + np.maximum(w[0], 0) * largo[-1]
            + np.maximum(-w[0], 0) * corto[-1]
        ) - pagado[0] / actual[0]
        nominal = nuevo * relativo[-1]
        actual = np.maximum(capital[:, mes.fin - primero + 1], 0)
    dias = [mercados.dias[primero], *mercados.dias[primero : ultimo + 1]]
    return Curva(dias, capital, aportacion)


def rendimientos(capital: np.ndarray) -> np.ndarray:
    return np.divide(
        np.diff(capital), capital[..., :-1],
        out=np.zeros_like(capital[..., 1:]), where=capital[..., :-1] > 0,
    )


def sharpe(diario: np.ndarray) -> np.ndarray:
    desviacion = np.std(diario, axis=-1, ddof=1)
    media = np.mean(diario, axis=-1)
    return np.divide(media, desviacion, out=np.zeros_like(media), where=desviacion > 0) * np.sqrt(
        ANIO_BURSATIL
    )


def medidas(curva: Curva, desde: date = date.min, hasta: date = date.max) -> dict | None:
    """Rendimiento anual, Sharpe y peor caída de la primera cartera entre dos fechas; None sin datos."""
    indices = [i for i, d in enumerate(curva.dias) if desde <= d <= hasta]
    if len(indices) < 3:
        return None
    capital = curva.capital[0, indices]
    anios = (curva.dias[indices[-1]] - curva.dias[indices[0]]).days / 365.25
    final = max(capital[-1] / capital[0], 0)
    return {
        "anual": float(final ** (1 / anios) - 1),
        "sharpe": float(sharpe(rendimientos(capital))),
        "caida": float(np.max(1 - capital / np.maximum.accumulate(capital))),
        "anios": anios,
    }


def azar(meses: list[Mes], series: int, semilla: int) -> np.ndarray:
    """Los mismos tamaños cada mes, con el signo de cada mercado a cara o cruz."""
    tamanos = np.abs(np.array([m.pesos for m in meses]))
    signos = np.random.default_rng(semilla).integers(0, 2, (series, *tamanos.shape)) * 2 - 1
    return tamanos * signos


def evaluar(mercados: Mercados, especificacion: dict, parametros: dict, series: int = SERIES_AZAR) -> dict:
    meses = decidir(mercados, parametros["volatilidad_objetivo"], parametros["apalancamiento_maximo"])
    gastos = costes(mercados, especificacion)
    regla = np.array([m.pesos for m in meses])
    curva = simular(mercados, meses, regla[None], gastos)
    resultado = medidas(curva)
    azares = azar(meses, series, SEMILLA)
    # Por lotes de 200: las mil a la vez ocupan demasiada memoria.
    de_azar = np.concatenate([
        sharpe(rendimientos(simular(mercados, meses, azares[i : i + 200], gastos).capital))
        for i in range(0, series, 200)
    ])
    superadas = int((resultado["sharpe"] > de_azar).sum())
    criterios = {
        "rendimiento anual > 0": resultado["anual"] > 0,
        f"Sharpe >= {parametros['sharpe_minimo']}": resultado["sharpe"] >= parametros["sharpe_minimo"],
        "supera al 95 % del azar": superadas >= 0.95 * series,
        f"caída <= {parametros['caida_maxima']:.0%}": resultado["caida"] <= parametros["caida_maxima"],
    }
    return {
        "meses": meses, "curva": curva, "regla": resultado, "superadas": superadas, "series": series,
        "azar_mediana": float(np.median(de_azar)), "criterios": criterios, "gastos": gastos,
        "aprueba": all(criterios.values()),
    }


def _linea(nombre: str, m: dict | None) -> str:
    if m is None:
        return f"| {nombre} | sin datos | | | |"
    return (
        f"| {nombre} | {m['anual']:+.2%} | {m['sharpe']:+.2f} | {m['caida']:.1%} | {m['anios']:.1f} |"
    )


def informe(mercados: Mercados, especificacion: dict, parametros: dict, r: dict) -> str:
    meses, curva, gastos = r["meses"], r["curva"], r["gastos"]
    regla = np.array([m.pesos for m in meses])
    cero = np.zeros(len(mercados.nombres))

    def otra(pesos: np.ndarray, con: Costes) -> dict:
        return medidas(simular(mercados, meses, pesos[None], con))

    cabecera = ["| | Anual | Sharpe | Peor caída | Años |", "|---|---|---|---|---|"]
    lineas = [
        "# E9.1 · Tendencia en varios mercados (solo descubrimiento)",
        "",
        f"Del {curva.dias[0]} al {curva.dias[-1]}, {len(meses)} meses.",
        "",
        *cabecera,
        _linea("**Regla, tras spread y swap**", r["regla"]),
        "",
        (f"Sharpe superior al de {r['superadas']} de {r['series']} carteras con signo al azar "
         f"(mediana del azar {r['azar_mediana']:+.2f})."),
        "",
        *(f"- {'Cumple' if ok else 'NO cumple'}: {nombre}" for nombre, ok in r["criterios"].items()),
        "",
        f"**{'APRUEBA' if r['aprueba'] else 'NO APRUEBA'}**",
        "",
        "## Solo para informar",
        "",
        *cabecera,
        _linea("Sin spread ni swap", otra(regla, Costes(cero, cero, cero))),
        _linea("Comprar siempre, mismos tamaños", otra(np.abs(regla), gastos)),
    ]
    if "US Oil" in mercados.nombres:
        petroleo = {**especificacion, "US Oil": {
            k: v for k, v in especificacion["US Oil"].items() if k != "punto"
        }}
        lineas.append(_linea("Swap del petróleo como % anual", otra(regla, costes(mercados, petroleo))))
    lineas.append(_linea("Hasta 2012", medidas(curva, hasta=date(2012, 12, 31))))
    lineas.append(_linea("Desde 2013 (tras publicarse)", medidas(curva, desde=date(2013, 1, 1))))
    for decada in range(curva.dias[0].year // 10 * 10, curva.dias[-1].year + 1, 10):
        lineas.append(_linea(
            f"Años {decada}", medidas(curva, date(decada, 1, 1), date(decada + 9, 12, 31))
        ))
    anios = r["regla"]["anios"]
    bruto = np.abs(regla).sum(axis=1)
    lineas += [
        "",
        (f"Apalancamiento medio {bruto.mean():.2f}; meses en el máximo: "
         f"{int((bruto >= parametros['apalancamiento_maximo'] - 1e-9).sum())}."),
        "",
        "| Mercado | Meses con posición | Aportación media anual |",
        "|---|---|---|",
    ]
    for j, nombre in enumerate(mercados.nombres):
        lineas.append(
            f"| {nombre} | {int((regla[:, j] != 0).sum())} | {curva.aportacion[j] / anios:+.2%} |"
        )
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    """Solo carga hasta el fin del descubrimiento: la reserva no se lee."""
    parametros = config["multiactivo"]
    fin = parametros["fin_descubrimiento"]
    especificacion = parametros["mercados"]
    series = {nombre: diarios.cargar(raiz, nombre, fin) for nombre in especificacion}
    mercados = alinear(series, fin)
    resultado = evaluar(mercados, especificacion, parametros)
    texto = informe(mercados, especificacion, parametros, resultado)
    salida = raiz / "datos" / "resultados" / "multiactivo.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    return texto
