"""Economía del activo (E1.14): ¿tiene esperanza positiva comprar a intervalos fijos, sin reglas de velas?"""

import random
from collections.abc import Sequence
from pathlib import Path
from statistics import NormalDist, fmean
from typing import NamedTuple

from zentora.analisis.estructura import invertir, rango_tipico
from zentora.laboratorio.simulador import swap_usd
from zentora.laboratorio.tramos import limites
from zentora.mercado import velas
from zentora.mercado.velas import Vela

DIA = 86400
STOPS = (2, 4, 8, 16, 32, 64)  # Distancia del stop al precio, en rangos típicos de 1m.
TIEMPOS = (30, 120, 480, 1440)  # Minutos máximos que se mantiene la operación.
PASO = 30  # Una entrada cada 30 minutos.
ALFA = 0.05  # Se reparte entre las variantes (STOPS × TIEMPOS): corrección de Bonferroni.


class Modelo(NamedTuple):
    """Costes de una operación, en unidades de precio."""

    spread: float  # Se paga al abrir (se compra al ask).
    swap_anual: float  # Fracción anual del valor de la posición, por noche.
    swap_dias: tuple[float, ...]  # Peso de cada noche, de domingo a sábado.


class Operacion(NamedTuple):
    epoch: int  # Apertura.
    stop: int  # En rangos típicos.
    tiempo: int  # Minutos máximos.
    r_bruto: float  # Sin spread ni swap, en múltiplos de la distancia al stop.
    r_neto: float  # Con ellos, en múltiplos de la pérdida hasta el stop (distancia + spread).
    parada: bool  # Salió por el stop.


class Fila(NamedTuple):
    stop: int
    tiempo: int
    n: int
    parada_pct: float
    r_bruto: float  # Media de R sin costes.
    r_neto: float  # Media de R con costes.
    r_bajo: float  # Límite inferior del intervalo bootstrap por días (una cola, con corrección).
    positiva: bool  # r_bajo > 0.


def simular(
    minutos: list[Vela],
    modelo: Modelo,
    ventana: int,
    desde: int,
    hasta: int,
    paso: int = PASO,
    stops: Sequence[int] = STOPS,
    tiempos: Sequence[int] = TIEMPOS,
) -> list[Operacion]:
    """Compra a intervalos fijos en [desde, hasta) y la mantiene hasta el stop o el tiempo máximo.

    Entra a la apertura (más el spread). Solo se entra si caben `max(tiempos)` velas antes de
    `hasta`, así que nada de lo que mira ocurre fuera del tramo. El stop usa el mínimo de cada
    vela; si abre por debajo, sale a la apertura (peor).
    """
    stops = sorted(stops)
    maximo = max(tiempos)
    resultado = []
    for i in range(ventana, len(minutos) - maximo):
        inicio = minutos[i].epoch
        if not desde <= inicio or inicio + maximo * 60 > hasta:
            continue
        if (inicio // 60) % paso:
            continue
        rango = rango_tipico(minutos, i, ventana)
        if not rango:
            continue
        entrada = minutos[i].open
        niveles = [entrada - s * rango for s in stops]
        salida_stop: dict[int, tuple[int, float]] = {}  # stop -> (vela, precio de salida)
        cierres: dict[int, float] = {}
        k = 0
        for j in range(i, i + maximo):
            vela = minutos[j]
            while k < len(stops) and vela.low <= niveles[k]:
                salida_stop[stops[k]] = (j, min(niveles[k], vela.open))
                k += 1
            transcurridos = j - i + 1
            if transcurridos in tiempos:
                cierres[transcurridos] = vela.close
            # Si ya saltaron todos los stops, solo faltan los cierres de los tiempos aún por llegar
            # y estos ya no cambian el resultado: pasado el último stop, todo sale por stop.
            if k == len(stops) and all(t in cierres or t > transcurridos for t in tiempos):
                break
        for s in stops:
            for t in tiempos:
                golpe = salida_stop.get(s)
                if golpe and golpe[0] - i + 1 <= t:
                    j, precio = golpe
                    fin, parada = minutos[j].epoch + 60, True
                else:
                    precio, fin, parada = cierres[t], inicio + t * 60, False
                distancia = s * rango
                bruto = (precio - entrada) / distancia
                swap = swap_usd(entrada, inicio, fin, 1.0, _como_costes(modelo))
                neto = (precio - entrada - modelo.spread - swap) / (distancia + modelo.spread)
                resultado.append(Operacion(inicio, s, t, bruto, neto, parada))
    return resultado


def _como_costes(modelo: Modelo):
    """`swap_usd` espera un `Costes` completo; solo mira el swap y el contrato."""
    from zentora.laboratorio.simulador import Costes

    return Costes(1.0, modelo.spread, 0.0, modelo.swap_anual, modelo.swap_dias, 0.0, 0.0, 0.0)


def limite_inferior(
    operaciones: list[Operacion], variantes: int = 1, repeticiones: int = 500, semilla: int = 1
) -> float:
    """Límite inferior de la media de R neta: bootstrap por días (las operaciones de un día van juntas)."""
    por_dia: dict[int, list[float]] = {}
    for op in operaciones:
        por_dia.setdefault(op.epoch // DIA, []).append(op.r_neto)
    dias = [(sum(v), len(v)) for v in por_dia.values()]
    if len(dias) < 2:
        return float("-inf")
    azar = random.Random(semilla)
    medias = []
    for _ in range(repeticiones):
        muestra = [azar.choice(dias) for _ in dias]
        medias.append(sum(s for s, _ in muestra) / sum(n for _, n in muestra))
    media = fmean(medias)
    desviacion = (sum((m - media) ** 2 for m in medias) / (len(medias) - 1)) ** 0.5
    z = NormalDist().inv_cdf(1 - ALFA / variantes)  # Una cola, repartida entre las variantes.
    return fmean(op.r_neto for op in operaciones) - z * desviacion


def resumir(operaciones: list[Operacion]) -> list[Fila]:
    filas = []
    variantes = len({o.stop for o in operaciones}) * len({o.tiempo for o in operaciones})
    for s in sorted({o.stop for o in operaciones}):
        for t in sorted({o.tiempo for o in operaciones}):
            grupo = [o for o in operaciones if o.stop == s and o.tiempo == t]
            if not grupo:
                continue
            bajo = limite_inferior(grupo, variantes)
            filas.append(
                Fila(
                    s, t, len(grupo), 100 * sum(o.parada for o in grupo) / len(grupo),
                    fmean(o.r_bruto for o in grupo), fmean(o.r_neto for o in grupo), bajo, bajo > 0,
                )
            )
    return filas


def modelo_de(config: dict, simbolo: str, precio: float) -> tuple[Modelo, str]:
    """Costes de MT5 de BOOM500 (config); en los demás se escalan por precio **(supuesto)**."""
    datos = config["mt5"]["simbolos"]["BOOM500"]
    swap = -datos["swap_largo"] / 100
    dias = tuple(datos["swap_dias"])
    if simbolo == "BOOM500":
        return Modelo(datos["spread_visto"], swap, dias), "spread real de MT5"
    relativo = datos["spread_visto"] / 6479.6  # Precio visto con ese spread.
    return Modelo(relativo * abs(precio), swap, dias), "spread supuesto: la misma fracción del precio"


def analizar(raiz: Path, config: dict, simbolo: str) -> tuple[list[Fila], str] | None:
    ruta = velas.ruta_historico(raiz, simbolo, 60)
    if not ruta.exists():
        return None
    datos = velas.cargar(ruta)
    if simbolo.startswith("CRASH"):
        datos = invertir(datos)  # Los spikes de Crash van hacia abajo: se mira la venta como una compra.
    fechas = limites(config)
    desde, hasta = fechas["entrenamiento"][0], fechas["validacion"][1]  # La reserva no se toca.
    modelo, nota = modelo_de(config, simbolo, abs(datos[len(datos) // 2].close))
    ops = simular(datos, modelo, config["estrategia"]["velas_rango"], desde, hasta)
    return resumir(ops), nota


def informe(resultados: dict[str, tuple[list[Fila], str]]) -> str:
    variantes = len(next(iter(resultados.values()))[0])
    lineas = [
        "# Economía del activo (E1.14)",
        ("Compra (en Crash, venta) cada 30 minutos sin mirar velas, con stop a S rangos típicos y salida "
         "al tiempo máximo T. R = resultado dividido entre lo que se pierde si salta el stop. Solo "
         f"entrenamiento y validación (la reserva no se toca). {variantes} variantes (S × T): se marca "
         "«POSITIVA» solo si el límite inferior de la media neta (bootstrap por días, corrección por las "
         f"{variantes} variantes) es mayor que 0."),
        "",
    ]
    for simbolo, (filas, nota) in resultados.items():
        lineas += [
            f"## {simbolo} ({nota})",
            "| stop (rangos) | tiempo (min) | operaciones | paradas % | R bruta | R neta | límite inferior | |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for f in filas:
            lineas.append(
                f"| {f.stop} | {f.tiempo} | {f.n} | {f.parada_pct:.1f} | {f.r_bruto:+.3f} | {f.r_neto:+.3f} | "
                f"{f.r_bajo:+.3f} | {'POSITIVA' if f.positiva else ''} |"
            )
        lineas.append("")
    positivas = [
        (s, f) for s, (filas, _) in resultados.items() for f in filas if f.positiva
    ]
    if positivas:
        lineas.append(
            "**Variantes con esperanza positiva tras costes:** "
            + ", ".join(f"{s} (stop {f.stop}, {f.tiempo} min: {f.r_neto:+.3f} R)" for s, f in positivas)
            + "."
        )
    else:
        lineas.append(
            "**Veredicto: ninguna variante tiene esperanza positiva tras costes** en ningún índice."
        )
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict, simbolos: list[str]) -> str:
    resultados = {}
    for simbolo in simbolos:
        hecho = analizar(raiz, config, simbolo)
        if hecho:
            resultados[simbolo] = hecho
    if not resultados:
        raise SystemExit("No hay datos. Ejecuta antes: python -m zentora descargar")
    texto = informe(resultados)
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "economia.md").write_text(texto, encoding="utf-8")
    return texto
