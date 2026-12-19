"""Datos que no son precio en BTC (E8.10): ¿cambian el movimiento de 1H el funding, el interés abierto, los ratios y la macro?"""

from bisect import bisect_left, bisect_right, insort
from collections import deque
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from typing import NamedTuple

from nexa.analisis.estructura import invertir, rango_tipico
from nexa.analisis.liquidez import recorrer
from nexa.analisis.medidas import medir
from nexa.laboratorio import btc
from nexa.laboratorio.costes_binance import CostesBinance
from nexa.laboratorio.tramos import limites
from nexa.mercado import binance, binance_metricas, macro
from nexa.mercado.binance import Funding
from nexa.mercado.binance_metricas import Metrica
from nexa.mercado.velas import Vela, agrupar

HORA = 3600
K = 2  # Recorrido: rangos típicos de 1H.
HORIZONTE = 24  # Horas.
VENTANA_PERCENTIL = 30 * 24  # Horas anteriores con las que se calcula el percentil.
RETRASO_METRICAS = 300  # Solo se usan métricas con 5 minutos de antigüedad **(supuesto)**.
CERCA_MACRO = 6  # Horas.


class Hora(NamedTuple):
    """Lo que se sabe al cerrar una vela de 1H y lo que hizo después el precio."""

    epoch: int  # Cierre de la vela (y entrada a la apertura de la vela de 5m que empieza ahí).
    rasgos: dict[str, float | None]
    sube: bool | None  # Llegó antes a +K que a -K; None si a ninguno o a los dos en una vela.
    coste_r: float  # Comisión y deslizamiento de ida y vuelta, en veces el recorrido.


class Percentil:
    """Percentil de cada valor entre los `ventana` anteriores (el propio valor no cuenta)."""

    def __init__(self, ventana: int = VENTANA_PERCENTIL, minimo: int = 100):
        self._cola: deque[float] = deque()
        self._orden: list[float] = []
        self._ventana, self._minimo = ventana, minimo

    def siguiente(self, valor: float | None) -> float | None:
        if valor is None:
            return None
        resultado = None
        if len(self._orden) >= self._minimo:
            resultado = (bisect_left(self._orden, valor) + bisect_right(self._orden, valor)) / (2 * len(self._orden))
        self._cola.append(valor)
        insort(self._orden, valor)
        if len(self._cola) > self._ventana:
            viejo = self._cola.popleft()
            del self._orden[bisect_left(self._orden, viejo)]
        return resultado


class Serie:
    """Valor de una serie con marca de tiempo en cualquier momento, sin mirar el futuro."""

    def __init__(self, epochs: list[int], valores: list[float]):
        self._epochs, self._valores = epochs, valores

    def en(self, momento: int, antiguedad_maxima: int) -> float | None:
        i = bisect_right(self._epochs, momento) - 1
        if i < 0 or momento - self._epochs[i] > antiguedad_maxima:
            return None
        return self._valores[i]

    def media(self, desde: int, hasta: int) -> float | None:
        """Media de los valores con marca en (desde, hasta]."""
        i, j = bisect_right(self._epochs, desde), bisect_right(self._epochs, hasta)
        return sum(self._valores[i:j]) / (j - i) if j > i else None


def _serie(metricas: list[Metrica], campo: str) -> Serie:
    """Serie de una medida, sin los momentos en que Binance la dejó vacía."""
    pares = [(m.epoch, getattr(m, campo)) for m in metricas if getattr(m, campo) is not None]
    return Serie([e for e, _ in pares], [v for _, v in pares])


def _cambio(actual: float | None, antes: float | None) -> float | None:
    return None if actual is None or not antes else actual / antes - 1


def observar(
    datos: list[Vela],
    metricas: list[Metrica],
    cobros: list[Funding],
    calendario: macro.Calendario,
    parametros: dict,
    costes: CostesBinance,
    desde: int,
    hasta: int,
    granularidad: int = 300,
    k: float = K,
    horizonte: int = HORIZONTE,
) -> list[Hora]:
    """Una `Hora` por cada vela de 1H cerrada en [desde, hasta) cuyo recorrido también cae antes de `hasta`.

    Los percentiles se calculan con todas las horas desde el principio de los datos, para que en `desde`
    ya tengan sus 30 días; ninguna hora usa nada posterior a su cierre.
    """
    horas = agrupar(datos, HORA, granularidad)
    abajo = list(recorrer(horas, HORA, parametros))
    arriba = list(recorrer(invertir(horas), HORA, parametros))
    cuatro = agrupar(datos, 4 * HORA, granularidad)
    cierres_cuatro = [v.epoch + 4 * HORA for v in cuatro]
    posicion = {v.epoch: i for i, v in enumerate(datos)}
    interes = _serie(metricas, "interes")
    top = _serie(metricas, "ratio_top_posiciones")
    cuentas = _serie(metricas, "ratio_cuentas")
    taker = _serie(metricas, "ratio_taker")
    funding = Serie([c.epoch for c in cobros], [c.tasa for c in cobros])
    percentiles = {n: Percentil() for n in ("oi_1h", "oi_4h", "top", "cuentas", "taker")}
    ventana = parametros["velas_rango"]
    largo = horizonte * HORA // granularidad
    ultima_abajo = ultima_arriba = None
    resultado = []
    for m, vela in enumerate(horas):
        cierre = vela.epoch + HORA
        if abajo[m].barrida:
            ultima_abajo = cierre
        if arriba[m].barrida:
            ultima_arriba = cierre
        visto = cierre - RETRASO_METRICAS
        oi = interes.en(visto, 900)
        rasgos: dict[str, float | None] = {
            "funding": funding.en(cierre, 9 * HORA),
            "oi_1h": _cambio(oi, interes.en(visto - HORA, 900)),
            "oi_4h": _cambio(oi, interes.en(visto - 4 * HORA, 900)),
            "oi_24h": _cambio(oi, interes.en(visto - 24 * HORA, 900)),
            "top": top.en(visto, 900),
            "cuentas": cuentas.en(visto, 900),
            "taker": taker.media(visto - HORA, visto),
        }
        for nombre, calculo in percentiles.items():
            rasgos[f"pct_{nombre}"] = calculo.siguiente(rasgos[nombre])
        rango = rango_tipico(horas, m + 1, ventana)  # Incluye la vela que acaba de cerrar.
        if not rango or not desde <= cierre or cierre + horizonte * HORA > hasta:
            continue
        i = posicion.get(cierre)
        if i is None or i + largo > len(datos) or datos[i + largo - 1].epoch - cierre != (largo - 1) * granularidad:
            continue
        precio, entrada = vela.close, datos[i].open
        debajo = [z[0] for z in abajo[m].zonas if z[0] < precio]
        encima = [z[0] for z in arriba[m].zonas if z[0] < -precio]
        c4 = bisect_right(cierres_cuatro, cierre)
        rasgos.update({
            "horas_hasta_macro": calendario.horas_hasta(cierre),
            "horas_desde_macro": calendario.horas_desde(cierre),
            "ret_1h": (precio - vela.open) / rango,
            "ret_4h": (precio - horas[m - 3].open) / rango if m >= 3 else None,
            "ret_24h": (precio - horas[m - 23].open) / rango if m >= 23 else None,
            "fuerza_1h": medir(horas[max(0, m - 89): m + 1]).fuerza,
            "fuerza_4h": medir(cuatro[max(0, c4 - 30): c4]).fuerza if c4 >= 3 else None,
            "zona_abajo": (precio - max(debajo)) / rango if debajo else None,
            "zona_arriba": (-precio - max(encima)) / rango if encima else None,
            "horas_barrida_abajo": (cierre - ultima_abajo) / HORA if ultima_abajo else None,
            "horas_barrida_arriba": (cierre - ultima_arriba) / HORA if ultima_arriba else None,
            "rango_relativo": rango / precio,
            "hora_dia": float(datetime.fromtimestamp(cierre, UTC).hour),
            "dia_semana": float(datetime.fromtimestamp(cierre, UTC).weekday()),
        })
        techo, suelo = entrada + k * rango, entrada - k * rango
        sube = None
        for j in range(i, i + largo):
            toca_techo, toca_suelo = datos[j].high >= techo, datos[j].low <= suelo
            if toca_techo or toca_suelo:
                sube = None if toca_techo and toca_suelo else toca_techo
                break
        coste = 2 * (costes.comision + costes.deslizamiento) * entrada / (k * rango)
        resultado.append(Hora(cierre, rasgos, sube, coste))
    return resultado


# ----------------------------------------------------------------- comparaciones


def _banda(nombre: str, desde: float, hasta: float) -> Callable[[Hora], bool]:
    def pertenece(h: Hora) -> bool:
        valor = h.rasgos.get(nombre)
        return valor is not None and desde <= valor < hasta

    return pertenece


def dimensiones() -> list[tuple[str, str, Callable[[Hora], bool]]]:
    lista: list[tuple[str, str, Callable[[Hora], bool]]] = [
        ("funding", "negativo", _banda("funding", float("-inf"), 0.0)),
        ("funding", "0 a 0,01 %", _banda("funding", 0.0, 0.0001 + 1e-12)),
        ("funding", "más de 0,01 %", _banda("funding", 0.0001 + 1e-12, float("inf"))),
    ]
    for nombre, titulo in (
        ("pct_oi_1h", "interés abierto 1 h"),
        ("pct_oi_4h", "interés abierto 4 h"),
        ("pct_top", "largos/cortos de los grandes"),
        ("pct_cuentas", "largos/cortos de todas las cuentas"),
        ("pct_taker", "volumen comprador/vendedor 1 h"),
    ):
        lista += [
            (titulo, "20 % más bajo (30 días)", _banda(nombre, 0.0, 0.2)),
            (titulo, "medio", _banda(nombre, 0.2, 0.8)),
            (titulo, "20 % más alto (30 días)", _banda(nombre, 0.8, 1.0 + 1e-9)),
        ]
    lista += [
        ("macro", f"dato en las próximas {CERCA_MACRO} h", _banda("horas_hasta_macro", 0.0, CERCA_MACRO)),
        ("macro", f"dato en las últimas {CERCA_MACRO} h", _banda("horas_desde_macro", 0.0, CERCA_MACRO)),
        ("macro", f"sin dato a menos de {CERCA_MACRO} h",
         lambda h: not _banda("horas_hasta_macro", 0.0, CERCA_MACRO)(h)
         and not _banda("horas_desde_macro", 0.0, CERCA_MACRO)(h)),
    ]
    return lista


class Fila(NamedTuple):
    dimension: str
    tramo: str
    horas: int  # Horas del tramo (con o sin resultado).
    llega_pct: float  # Horas que llegan a +K o a -K (más movimiento).
    n: int  # Horas con resultado.
    sube_pct: float
    resto_pct: float
    diferencia: float
    p: float
    cambia: bool


def tablas(horas: list[Hora], repeticiones: int = 300) -> list[Fila]:
    comparaciones = dimensiones()
    umbral = btc.ALFA / len(comparaciones)
    filas = []
    como_momentos = [btc.Momento(h.epoch, "", None, None, None, None, 0.0, h.sube) for h in horas]
    for dimension, tramo, pertenece in comparaciones:
        dentro = [h for h in horas if pertenece(h)]
        if not dentro:
            continue
        marcas = frozenset(h.epoch for h in dentro)
        sube, resto, p, n = btc.diferencia_por_dias(
            como_momentos, lambda m, marcas=marcas: m.epoch in marcas, repeticiones
        )
        llega = 100 * sum(h.sube is not None for h in dentro) / len(dentro)
        filas.append(Fila(dimension, tramo, len(dentro), llega, n, 100 * sube, 100 * resto,
                          100 * (sube - resto), p, n > 0 and p < umbral))
    return filas


def informe(horas: list[Hora], filas: list[Fila], contexto: dict) -> str:
    validos = [h for h in horas if h.sube is not None]
    tasa = 100 * sum(h.sube for h in validos) / len(validos)
    coste = median(h.coste_r for h in horas)
    necesaria = 100 * (1 + coste) / 2
    lineas = [
        "# Datos que no son precio en BTC (E8.10)",
        (f"Al cierre de cada vela de 1H del {contexto['desde']} al {contexto['hasta']} (solo entrenamiento y validación; "
         f"la reserva no se toca): ¿llega el precio antes a +{K} rangos típicos de 1H que a -{K}, en {HORIZONTE} h? "
         f"{len(horas)} horas, {len(validos)} con resultado; tasa general de «sube primero» **{tasa:.2f} %**."),
        (f"Costes de ida y vuelta: mediana de {coste:.3f} veces el recorrido; con objetivo igual al stop hace falta "
         f"acertar más del **{necesaria:.1f} %** (o, en venta, que «sube» baje de {100 - necesaria:.1f} %)."),
        (f"Cada tramo frente al resto, con bootstrap por días y Bonferroni: se marca si p < {btc.ALFA}/{len(filas)}. "
         "Percentiles con los 30 días anteriores. «Llega %» = horas que tocan +K o -K (cuánto se mueve)."),
        "",
        "| dimensión | tramo | horas | llega % | con resultado | sube % | resto % | diferencia | p | cambia |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        lineas.append(
            f"| {f.dimension} | {f.tramo} | {f.horas} | {f.llega_pct:.1f} | {f.n} | {f.sube_pct:.2f} | "
            f"{f.resto_pct:.2f} | {f.diferencia:+.2f} | {f.p:.4f} | {'SÍ' if f.cambia else 'no'} |"
        )
    cambios = [f for f in filas if f.cambia]
    utiles = [f for f in cambios if f.sube_pct > necesaria or f.sube_pct < 100 - necesaria]
    lineas.append("")
    if cambios:
        lineas.append(
            "**La probabilidad del movimiento cambia** en: "
            + ", ".join(f"{f.dimension} {f.tramo} ({f.sube_pct:.2f} % frente a {f.resto_pct:.2f} %)" for f in cambios)
            + f". Tramos que además superan lo necesario para cubrir costes: {len(utiles)}."
        )
    else:
        lineas.append("**La probabilidad del movimiento NO cambia** en ningún tramo.")
    return "\n".join(lineas) + "\n"


def cargar_todo(raiz: Path, config: dict) -> tuple[list[Vela], list[Metrica], list[Funding], macro.Calendario]:
    datos, _ = btc.cargar(raiz, config)
    simbolo = config["binance"]["simbolo"]
    ruta = binance_metricas.ruta_metricas(raiz, simbolo)
    if not ruta.exists():
        raise SystemExit("No hay métricas de Binance. Ejecuta antes: python -m nexa descargar-binance")
    cobros = binance.cargar_funding(binance.ruta_funding(raiz, simbolo))
    return datos, binance_metricas.cargar(ruta), cobros, macro.Calendario(macro.cargar())


def preparar(raiz: Path, config: dict) -> list[Hora]:
    datos, metricas, cobros, calendario = cargar_todo(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    fechas = limites(config, "binance")
    desde = max(fechas["entrenamiento"][0], metricas[0].epoch + VENTANA_PERCENTIL * HORA)
    hasta = fechas["validacion"][1]  # La reserva no se toca.
    return observar(datos, metricas, cobros, calendario, config["estrategia"], costes, desde, hasta,
                    ajustes["granularidad"])


def ejecutar(raiz: Path, config: dict) -> str:
    horas = preparar(raiz, config)
    if not horas:
        raise SystemExit("No hay horas observables en entrenamiento y validación.")
    contexto = {"desde": btc.velas_fecha(horas[0].epoch), "hasta": btc.velas_fecha(horas[-1].epoch)}
    texto = informe(horas, tablas(horas), contexto)
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_datos.md").write_text(texto, encoding="utf-8")
    return texto
