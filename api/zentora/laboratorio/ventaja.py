"""Test de ventaja (E1.9): ¿cambia la probabilidad de spike cerca de las zonas, tras una barrida o con el tiempo?"""

import argparse
from bisect import bisect_right
from math import sqrt
from pathlib import Path
from statistics import NormalDist
from typing import NamedTuple

import yaml

from zentora.analisis.estructura import es_spike, invertir, rango_tipico
from zentora.analisis.liquidez import recorrer
from zentora.laboratorio.tramos import limites
from zentora.mercado import velas
from zentora.mercado.velas import Vela, agrupar

RAIZ = Path(__file__).resolve().parents[3]
QUINCE_MINUTOS = 900
ALFA = 0.05

# Cada dimensión parte los minutos en tramos que no se solapan: (nombre, desde, hasta), hasta excluido.
CERCANIA = (  # Distancia a la zona de liquidez más cercana por debajo, en rangos típicos.
    ("zona a menos de 1 rango", 0, 1),
    ("zona a 1-3 rangos", 1, 3),
    ("zona a 3-10 rangos", 3, 10),
    ("zona a más de 10 rangos", 10, float("inf")),
)
BARRIDA = (  # Minutos desde la última barrida de 15m.
    ("barrida hace 0-15 min", 0, 15),
    ("barrida hace 15-60 min", 15, 60),
    ("barrida hace 60-240 min", 60, 240),
)
ESPERA = (  # Velas de 1m desde el último spike (0 = la propia vela es spike).
    ("último spike hace 0 velas", 0, 1),
    ("último spike hace 1-2", 1, 3),
    ("último spike hace 3-5", 3, 6),
    ("último spike hace 6-10", 6, 11),
    ("último spike hace 11-20", 11, 21),
    ("último spike hace 21-40", 21, 41),
    ("último spike hace más de 40", 41, float("inf")),
)


class Minuto(NamedTuple):
    """Lo que se sabe al cerrar una vela de 1m, y si la siguiente fue spike."""

    cercania: float | None  # Rangos típicos hasta la zona más cercana por debajo; None si no hay.
    desde_barrida: int | None  # Minutos desde la última barrida; None si no hubo.
    desde_spike: int | None  # Velas desde el último spike; None si no hubo.
    spike_siguiente: bool


class Fila(NamedTuple):
    dimension: str
    tramo: str
    n: int
    spikes: int
    tasa: float
    bajo: float  # Intervalo de Wilson al 95 %.
    alto: float
    tasa_resto: float  # Tasa en el resto de minutos de esa dimensión.
    p: float
    cambia: bool  # p menor que 0,05 dividido entre el número de comparaciones.


def observar(minutos: list[Vela], parametros: dict, desde: int, hasta: int) -> list[Minuto]:
    """Un `Minuto` por cada vela de 1m cuya siguiente vela cae en [desde, hasta).

    Solo usa velas cerradas hasta el cierre de cada una; el spike de la vela siguiente es lo
    que se intenta predecir.
    """
    ventana = parametros["velas_rango"]
    es_spike_en = []
    for i, vela in enumerate(minutos):
        rango = rango_tipico(minutos, i, ventana)
        es_spike_en.append(rango is not None and es_spike(vela, rango, parametros["spike_veces"]))
    estados = list(recorrer(agrupar(minutos, QUINCE_MINUTOS), QUINCE_MINUTOS, parametros))
    cierres = [e.momento for e in estados]
    observaciones = []
    ultima_barrida: int | None = None
    ultimo_estado = -1
    ultimo_spike: int | None = None
    for i in range(len(minutos) - 1):
        if es_spike_en[i]:
            ultimo_spike = i
        cierre = minutos[i].epoch + 60
        posicion = bisect_right(cierres, cierre) - 1
        for k in range(ultimo_estado + 1, posicion + 1):  # Estados nuevos desde la vela anterior.
            if estados[k].barrida:
                ultima_barrida = estados[k].barrida.momento
        ultimo_estado = max(ultimo_estado, posicion)
        if i < ventana or not desde <= minutos[i + 1].epoch < hasta:
            continue
        cercania = None
        if posicion >= 0 and estados[posicion].rango:
            estado = estados[posicion]
            debajo = [z[0] for z in estado.zonas if z[0] < minutos[i].close]
            if debajo:
                cercania = (minutos[i].close - max(debajo)) / estado.rango
        observaciones.append(
            Minuto(
                cercania,
                None if ultima_barrida is None else (cierre - ultima_barrida) // 60,
                None if ultimo_spike is None else i - ultimo_spike,
                es_spike_en[i + 1],
            )
        )
    return observaciones


def wilson(exitos: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Intervalo de Wilson de una proporción."""
    if n == 0:
        return 0.0, 1.0
    p = exitos / n
    centro = (p + z * z / (2 * n)) / (1 + z * z / n)
    margen = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centro - margen), min(1.0, centro + margen)


def p_dos_proporciones(k1: int, n1: int, k2: int, n2: int) -> float:
    """Valor p (dos colas) de que dos proporciones sean distintas, con varianza conjunta."""
    if n1 == 0 or n2 == 0:
        return 1.0
    conjunta = (k1 + k2) / (n1 + n2)
    error = sqrt(conjunta * (1 - conjunta) * (1 / n1 + 1 / n2))
    if error == 0:
        return 1.0
    z = (k1 / n1 - k2 / n2) / error
    return 2 * (1 - NormalDist().cdf(abs(z)))


def _valor(minuto: Minuto, dimension: str):
    return {"cercania": minuto.cercania, "barrida": minuto.desde_barrida, "espera": minuto.desde_spike}[
        dimension
    ]


def tablas(observaciones: list[Minuto]) -> list[Fila]:
    """Tasa de spike de cada tramo frente al resto de su dimensión, con corrección por comparaciones."""
    dimensiones = {"cercania": CERCANIA, "barrida": BARRIDA, "espera": ESPERA}
    comparaciones = sum(len(t) for t in dimensiones.values())
    umbral = ALFA / comparaciones
    filas = []
    for dimension, tramos in dimensiones.items():
        valores = [(_valor(m, dimension), m.spike_siguiente) for m in observaciones]
        con_dato = [(v, s) for v, s in valores if v is not None]
        for nombre, desde, hasta in tramos:
            dentro = [s for v, s in con_dato if desde <= v < hasta]
            fuera = [s for v, s in valores if not (v is not None and desde <= v < hasta)]
            if not dentro:
                continue
            k, n = sum(dentro), len(dentro)
            bajo, alto = wilson(k, n)
            resto = sum(fuera) / len(fuera) if fuera else 0.0
            p = p_dos_proporciones(k, n, sum(fuera), len(fuera))
            filas.append(Fila(dimension, nombre, n, k, k / n, bajo, alto, resto, p, p < umbral))
    return filas


def informe(simbolo: str, observaciones: list[Minuto], filas: list[Fila]) -> str:
    total = len(observaciones)
    spikes = sum(m.spike_siguiente for m in observaciones)
    cambios = [f for f in filas if f.cambia]
    lineas = [
        f"# Test de ventaja (E1.9): {simbolo}",
        (f"{total} minutos observados (solo entrenamiento y validación), {spikes} con spike en la vela "
         f"siguiente: tasa general {100 * spikes / total:.2f} % por vela de 1m."),
        (f"Cada tramo se compara con el resto de su dimensión. Marcado si p < {ALFA}/{len(filas)} "
         "(corrección de Bonferroni). Las velas seguidas no son independientes, así que los intervalos "
         "son optimistas. Si un tramo cambia de verdad, sus vecinos pueden marcarse por contraste."),
        "",
        "| dimensión | tramo | minutos | spikes | tasa % | IC 95 % | resto % | p | cambia |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        lineas.append(
            f"| {f.dimension} | {f.tramo} | {f.n} | {f.spikes} | {100 * f.tasa:.2f} | "
            f"{100 * f.bajo:.2f}-{100 * f.alto:.2f} | {100 * f.tasa_resto:.2f} | {f.p:.4f} | "
            f"{'SÍ' if f.cambia else 'no'} |"
        )
    lineas.append("")
    if cambios:
        lineas.append(
            "**Veredicto: la probabilidad de spike cambia** en: "
            + ", ".join(f"{f.tramo} ({100 * f.tasa:.2f} % frente a {100 * f.tasa_resto:.2f} %)" for f in cambios)
            + "."
        )
    else:
        lineas.append(
            "**Veredicto: la probabilidad de spike NO cambia** en ningún tramo. Ninguna regla de velas "
            "tendría ventaja: hay que avisar a Miguel antes de seguir (E1.9)."
        )
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict, simbolo: str) -> str:
    ruta = velas.ruta_historico(raiz, simbolo, 60)
    if not ruta.exists():
        raise SystemExit(f"No hay datos de {simbolo}. Ejecuta antes: python -m zentora descargar")
    datos = velas.cargar(ruta)
    if simbolo.startswith("CRASH"):
        datos = invertir(datos)  # Los spikes de Crash van hacia abajo: se miran reflejados.
    fechas = limites(config)
    # La reserva final no se toca: solo hasta el final de la validación.
    desde, hasta = fechas["entrenamiento"][0], fechas["validacion"][1]
    observaciones = observar(datos, config["estrategia"], desde, hasta)
    if not observaciones:
        raise SystemExit("No hay minutos observables en entrenamiento y validación.")
    texto = informe(simbolo, observaciones, tablas(observaciones))
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "ventaja.md").write_text(texto, encoding="utf-8")
    return texto


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    config = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    parser.add_argument("--indice", default=config["indices"][0])
    print(ejecutar(RAIZ, config, parser.parse_args().indice))


if __name__ == "__main__":
    main()
