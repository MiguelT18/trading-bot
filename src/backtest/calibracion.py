"""Ajusta las medidas de tendencia a lo que Miguel marcó y mide cuánto coinciden."""

import random
from collections import Counter
from statistics import median

from src.estrategia.medidas import Medidas, direccion

TEMPORALIDADES = ("1D", "4H", "1H", "30m", "15m", "5m", "1m")
VENTANAS = (12, 20, 30, 48, 60, 90)  # N posibles, en velas.
UMBRALES = tuple(i / 20 for i in range(41))  # De 0 a 2.
FRACCION_AJUSTE = 0.7
MINIMO_ETIQUETAS = 10


def partir(ids: list[str], semilla: int = 1) -> set[str]:
    """Casos que se usan para ajustar; el resto queda para comprobar."""
    mezclados = sorted(ids)
    random.Random(semilla).shuffle(mezclados)
    return set(mezclados[: round(FRACCION_AJUSTE * len(mezclados))])


def acuerdo(etiquetas: dict, medidas: dict, ids: list[str], n: int, umbral: float) -> float:
    return sum(direccion(medidas[i, n].fuerza, umbral) == etiquetas[i] for i in ids) / len(ids)


def calibrar(etiquetas: dict[str, str], medidas: dict[tuple[str, int], Medidas]) -> dict | None:
    """`etiquetas`: dirección que marcó Miguel por caso. Devuelve el mejor N y umbral."""
    if len(etiquetas) < MINIMO_ETIQUETAS:
        return None
    de_ajuste = partir(list(etiquetas))
    ajuste = [i for i in etiquetas if i in de_ajuste]
    prueba = [i for i in etiquetas if i not in de_ajuste]
    n, umbral = max(
        ((n, u) for n in VENTANAS for u in UMBRALES),
        key=lambda c: acuerdo(etiquetas, medidas, ajuste, *c),
    )
    # Referencia: responder siempre lo que él más marcó.
    habitual = Counter(etiquetas[i] for i in ajuste).most_common(1)[0][0]
    return {
        "n": n,
        "umbral": umbral,
        "ajuste": acuerdo(etiquetas, medidas, ajuste, n, umbral),
        "prueba": acuerdo(etiquetas, medidas, prueba, n, umbral),
        "referencia": sum(etiquetas[i] == habitual for i in prueba) / len(prueba),
        "casos_prueba": len(prueba),
    }


def informe(respuestas: list[dict], filas_medidas: list[dict]) -> list[str]:
    medidas = {
        (f["tf"], f["id"], int(f["n"])): Medidas(
            float(f["fuerza"]), float(f["eficiencia"]), float(f["r2"])
        )
        for f in filas_medidas
    }
    conocidos = {f["id"] for f in filas_medidas}
    lineas = []
    for tf in TEMPORALIDADES:
        propias = {(i, n): m for (t, i, n), m in medidas.items() if t == tf}
        etiquetas = {
            r["id"]: r[f"{tf}_dir"]
            for r in respuestas
            if r.get(f"{tf}_dir") and r["id"] in conocidos
        }
        resultado = calibrar(etiquetas, propias)
        if resultado is None:
            lineas.append(
                f"{tf}: {len(etiquetas)} marcadas; hacen falta al menos {MINIMO_ETIQUETAS}."
            )
            continue
        n = resultado["n"]
        lineas.append(
            f"{tf}: N = {n}, lateral si |F| < {resultado['umbral']:.2f}. Coincide contigo en el "
            f"{100 * resultado['ajuste']:.0f} % al ajustar y en el "
            f"{100 * resultado['prueba']:.0f} % de {resultado['casos_prueba']} casos no usados "
            f"(respondiendo siempre igual: {100 * resultado['referencia']:.0f} %)."
        )
        for nivel, nombre in (("1", "débil"), ("2", "media"), ("3", "fuerte")):
            ids = [
                r["id"]
                for r in respuestas
                if r["id"] in etiquetas
                and r.get(f"{tf}_fuerza") == nivel
                and etiquetas[r["id"]] != "lateral"
            ]
            if ids:
                lineas.append(
                    f"   fuerza {nombre}: {len(ids)} casos, |F| mediana "
                    f"{median(abs(propias[i, n].fuerza) for i in ids):.2f}, ER mediana "
                    f"{median(propias[i, n].eficiencia for i in ids):.2f}"
                )
    return lineas
