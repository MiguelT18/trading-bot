"""LightGBM con precio, liquidez, datos de Binance y calendario macro en BTC (E8.11): walk-forward contra el azar."""

import math
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from nexa.analisis.estructura import rango_tipico
from nexa.laboratorio import btc, btc_datos, btc_reglas
from nexa.laboratorio.btc_datos import Hora
from nexa.laboratorio.btc_reglas import Operacion, Resultado, Variante, Ventana
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import a_epoch, limites
from nexa.mercado.velas import Vela, agrupar

INICIO_PRUEBA = "2022-01-01"
MESES_PROBAR = 3
UMBRALES = (0.55, 0.60)  # Compra si la probabilidad de «sube» llega al umbral; vende si baja de 1 - umbral.
STOP = btc_datos.K  # Rangos típicos de 1H; el objetivo es el mismo recorrido (1R), como la etiqueta.
VARIANTES_PREVIAS = 60  # E8.3 (40), E8.4 (12) y E8.4-b (8): el umbral contra el azar es el 99 %.
ARBOLES = 300
PARAMETROS_MODELO = {  # Fijos, sin ajustar **(supuesto)**.
    "objective": "binary",
    "learning_rate": 0.03,
    "num_leaves": 15,
    "min_data_in_leaf": 200,
    "bagging_fraction": 0.8,
    "bagging_freq": 1,
    "feature_fraction": 0.8,
    "seed": 1,
    "deterministic": True,
    "num_threads": 1,
    "verbose": -1,
}


class Punto(NamedTuple):
    """Lo que `btc_reglas.resultados` necesita de cada entrada: momento y rango típico."""

    momento: int
    rango: float | None


def puntos(datos: list[Vela], ventana: int, granularidad: int = 300) -> list[Punto]:
    """Rango típico de 1H al cierre de cada vela, el mismo que usa `btc_datos.observar`."""
    horas = agrupar(datos, btc_datos.HORA, granularidad)
    return [Punto(v.epoch + btc_datos.HORA, rango_tipico(horas, m + 1, ventana)) for m, v in enumerate(horas)]


def nombres(horas: list[Hora]) -> list[str]:
    return sorted({n for h in horas for n in h.rasgos})


def matriz(horas: list[Hora], columnas: Sequence[str]):
    import numpy

    filas = [[math.nan if h.rasgos.get(c) is None else float(h.rasgos[c]) for c in columnas] for h in horas]
    return numpy.array(filas, dtype=float).reshape(len(horas), len(columnas))


def entrenar(horas: list[Hora], columnas: Sequence[str]):
    import lightgbm

    validas = [h for h in horas if h.sube is not None]
    conjunto = lightgbm.Dataset(matriz(validas, columnas), [float(h.sube) for h in validas],
                                feature_name=[f"x{i}" for i in range(len(columnas))])
    return lightgbm.train(PARAMETROS_MODELO, conjunto, ARBOLES)


def predecir(horas: list[Hora], lista_ventanas: list[Ventana]) -> tuple[dict[int, float], dict[str, float]]:
    """Probabilidad de «sube» de cada hora de prueba, con un modelo entrenado solo con etiquetas ya conocidas.

    Una hora entra en el entrenamiento si su recorrido (24 h) termina antes de empezar la ventana.
    Devuelve también la importancia media de cada característica.
    """
    columnas = nombres(horas)
    probabilidades: dict[int, float] = {}
    importancia = dict.fromkeys(columnas, 0.0)
    for ventana in lista_ventanas:
        pasado = [h for h in horas if h.epoch + btc_datos.HORIZONTE * btc_datos.HORA <= ventana.probar_desde]
        prueba = [h for h in horas if ventana.probar_desde <= h.epoch < ventana.probar_hasta]
        if not prueba or len({h.sube for h in pasado if h.sube is not None}) < 2:
            continue
        modelo = entrenar(pasado, columnas)
        for h, p in zip(prueba, modelo.predict(matriz(prueba, columnas)), strict=True):
            probabilidades[h.epoch] = float(p)
        ganancia = modelo.feature_importance("gain")
        total = sum(ganancia) or 1
        for c, valor in zip(columnas, ganancia, strict=True):
            importancia[c] += valor / total / len(lista_ventanas)
    return probabilidades, importancia


def senales(probabilidades: dict[int, float], umbral: float) -> list[tuple[int, int]]:
    lista = []
    for epoch in sorted(probabilidades):
        p = probabilidades[epoch]
        if p >= umbral:
            lista.append((epoch, 1))
        elif p <= 1 - umbral:
            lista.append((epoch, -1))
    return lista


def acierto(horas: list[Hora], probabilidades: dict[int, float]) -> float:
    """% de horas de prueba con resultado en que el modelo acierta el sentido (probabilidad frente a 0,5)."""
    pares = [(probabilidades[h.epoch] >= 0.5, h.sube) for h in horas if h.epoch in probabilidades and h.sube is not None]
    return 100 * sum(a == b for a, b in pares) / len(pares) if pares else 0.0


def informe(
    filas: dict[float, btc_reglas.Metricas],
    comprobaciones: dict[float, list[tuple[str, bool]]],
    importancia: dict[str, float],
    acierto_pct: float,
    tasa_base: float,
    contexto: dict,
) -> str:
    lineas = [
        "# LightGBM en BTC (E8.11)",
        (f"Fuera de muestra del {contexto['desde']} al {contexto['hasta']}, en ventanas de {MESES_PROBAR} meses; cada "
         "modelo se entrena con todas las horas anteriores cuyo resultado ya se conocía (la reserva no se toca). "
         f"Etiqueta: ¿llega antes a +{btc_datos.K} rangos típicos de 1H que a -{btc_datos.K}, en "
         f"{btc_datos.HORIZONTE} h? Operación: stop y objetivo a {STOP} rangos (1R), salida a las "
         f"{btc_datos.HORIZONTE} h, una a la vez, con comisión, deslizamiento y funding."),
        (f"El modelo acierta el sentido en el **{acierto_pct:.2f} %** de las horas de prueba (la clase mayoritaria "
         f"daría {max(tasa_base, 100 - tasa_base):.2f} %)."),
        "",
        btc_reglas.CABECERA,
    ]
    lineas += [btc_reglas._fila(f"umbral {u:.2f}", m) for u, m in filas.items()]
    for u, lista in comprobaciones.items():
        lineas += ["", f"**Criterio de DEC-039 con umbral {u:.2f}:**"]
        lineas += [f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in lista]
    alguna = any(all(ok for _, ok in lista) for lista in comprobaciones.values())
    lineas += [
        "",
        ("**Veredicto: alguna variante CUMPLE el criterio fuera de muestra.** Falta la reserva (una vez)."
         if alguna else "**Veredicto: ninguna variante cumple el criterio fuera de muestra.**"),
        "",
        "## Importancia de las características (media de las ventanas)",
        "| característica | importancia % |",
        "|---|---|",
    ]
    for nombre, valor in sorted(importancia.items(), key=lambda x: -x[1]):
        lineas.append(f"| {nombre} | {100 * valor:.1f} |")
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    datos, metricas, cobros, calendario = btc_datos.cargar_todo(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    fechas = limites(config, "binance")
    desde = max(fechas["entrenamiento"][0], metricas[0].epoch + btc_datos.VENTANA_PERCENTIL * btc_datos.HORA)
    hasta = fechas["validacion"][1]  # La reserva no se toca.
    horas = btc_datos.observar(datos, metricas, cobros, calendario, config["estrategia"], costes, desde, hasta,
                               granularidad)
    lista_ventanas = btc_reglas.ventanas(a_epoch(INICIO_PRUEBA), hasta, 0, MESES_PROBAR)
    probabilidades, importancia = predecir(horas, lista_ventanas)
    tabla: dict[tuple[int, int, int], Resultado] = btc_reglas.resultados(
        datos, puntos(datos, config["estrategia"]["velas_rango"], granularidad), btc_datos.HORA, costes,
        TablaFunding(cobros), desde, hasta, granularidad, (STOP,), 1, btc_datos.HORIZONTE,
    )
    tablas = {"1H": tabla}
    numero_variantes = VARIANTES_PREVIAS + len(UMBRALES)
    filas, comprobaciones = {}, {}
    for umbral in UMBRALES:
        variante = Variante("1H", f"ia {umbral:.2f}", STOP)
        operaciones: list[Operacion] = btc_reglas.operar(senales(probabilidades, umbral), tabla, variante)
        filas[umbral] = btc_reglas.medir(operaciones, btc_reglas.series_azar(operaciones, tablas, lista_ventanas))
        comprobaciones[umbral] = btc_reglas.criterio(filas[umbral], config, numero_variantes)
    validas = [h for h in horas if h.sube is not None and h.epoch >= lista_ventanas[0].probar_desde]
    tasa_base = 100 * sum(h.sube for h in validas) / len(validas) if validas else 50.0
    contexto = {
        "desde": datetime.fromtimestamp(lista_ventanas[0].probar_desde, UTC).strftime("%Y-%m-%d"),
        "hasta": btc.velas_fecha(hasta),
    }
    texto = informe(filas, comprobaciones, importancia, acierto(horas, probabilidades), tasa_base, contexto)
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_ia.md").write_text(texto, encoding="utf-8")
    return texto
