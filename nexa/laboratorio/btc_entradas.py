"""Las entradas de Miguel en BTC (E8.4-b): anticipada y pullback en 1H y 4H, contra el azar."""

import random
from bisect import bisect_left
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from nexa.analisis.estructura import es_maximo_giro, invertir
from nexa.analisis.liquidez import Estado, recorrer
from nexa.analisis.senales import vela_pequena
from nexa.laboratorio import btc, btc_reglas
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding, resultado_r
from nexa.laboratorio.tramos import a_epoch, limites
from nexa.mercado.velas import Vela, agrupar

ENTRADAS = ("anticipada", "pullback")
OBJETIVOS = ("liquidez", "2R")
VARIANTES_ANTERIORES = 52  # 40 de la economía (E8.3) y 12 reglas (E8.4).
ALTERNATIVAS = 30  # Entradas al azar por operación.


class Variante(NamedTuple):
    temporalidad: str
    entrada: str
    objetivo: str

    def nombre(self) -> str:
        return f"{self.temporalidad} {self.entrada} {self.objetivo}"


class Orden(NamedTuple):
    """Entrada en sentido de compra (en las ventas, con los precios reflejados)."""

    indice: int  # Vela de 5m en la que se entra.
    precio: float
    stop: float
    objetivo: float
    rango: float  # Rango típico de la temporalidad al decidir.


class Operacion(NamedTuple):
    epoch: int
    salida: int
    lado: int
    r_bruto: float
    r_neto: float
    objetivo: bool
    variante: Variante
    stop_rangos: float  # Distancias en rangos típicos, para repetirlas al azar.
    meta_rangos: float


def variantes() -> list[Variante]:
    return [Variante(t, e, o) for t in btc_reglas.TEMPORALIDADES for e in ENTRADAS for o in OBJETIVOS]


# ----------------------------------------------------------------- entradas


def _objetivo(tipo: str, precio: float, stop: float, maximos, alto: float, r: float) -> float | None:
    if tipo == "2R":
        return precio + r * (precio - stop)
    libres = [m for m in maximos if m > max(precio, alto)]
    return min(libres) if libres else None


def anticipadas(
    datos: list[Vela], epochs: list[int], estados: list[Estado], segundos: int, parametros: dict, tipo: str
) -> list[Orden]:
    """Orden pendiente unas velas pequeñas antes de la zona; una sola vez por zona."""
    usadas: set[int] = set()
    ordenes = []
    for estado in estados:
        if not estado.rango:
            continue
        inicio = bisect_left(epochs, estado.momento)
        fin = bisect_left(epochs, estado.momento + segundos)
        cuerpo = vela_pequena(datos, inicio, parametros["ventana_vela_pequena"])
        if cuerpo is None:
            continue
        for nivel, _, _, numero in estado.zonas:
            margen = parametros["tolerancia_iguales"] * estado.rango
            anteriores = [m for m in estado.minimos if m < nivel - margen]
            if numero in usadas or not anteriores:
                continue
            orden = nivel + parametros["velas_antes"] * cuerpo
            for j in range(max(inicio, 1), fin):
                if datos[j - 1].close > orden and datos[j].low <= orden:
                    precio = min(orden, datos[j].open)
                    usadas.add(numero)
                    stop = max(anteriores) - parametros["margen_stop"] * estado.rango
                    alto = max([precio, *(v.high for v in datos[inicio:j])])
                    meta = _objetivo(tipo, precio, stop, estado.maximos, alto, parametros["objetivo_r"])
                    if precio > stop and meta is not None:
                        ordenes.append(Orden(j, precio, stop, meta, estado.rango))
                    break
    return sorted(ordenes)


def maximos_menores(datos: list[Vela], n: int) -> tuple[list[int], list[float]]:
    """(primera vela en la que se conoce, precio) de cada máximo de giro de 5m."""
    hallados = [(k + n + 1, datos[k].high) for k in range(len(datos)) if es_maximo_giro(datos, k, n)]
    return [h[0] for h in hallados], [h[1] for h in hallados]


def pullbacks(
    datos: list[Vela],
    epochs: list[int],
    estados: list[Estado],
    segundos: int,
    parametros: dict,
    tipo: str,
    menores: tuple[list[int], list[float]],
) -> list[Orden]:
    """Tras la barrida: cambio de carácter en 5m y entrada en el retroceso, con un plazo."""
    conocidos, precios = menores
    ordenes = []
    for estado in estados:
        barrida = estado.barrida
        if not barrida:
            continue
        j = bisect_left(epochs, barrida.momento)
        alto, cambio = float("-inf"), False
        while j < len(datos) and epochs[j] < barrida.momento + segundos:
            vela = datos[j]
            if not cambio:
                if vela.low < barrida.extremo:
                    break
                alto = max(alto, vela.high)
                p = bisect_left(conocidos, j + 1) - 1
                cambio = p >= 0 and vela.close > precios[p]
            else:
                nivel = alto - parametros["retroceso"] * (alto - barrida.extremo)
                if vela.low <= nivel:
                    precio = min(nivel, vela.open)
                    stop = barrida.extremo - parametros["margen_stop"] * barrida.rango
                    meta = _objetivo(tipo, precio, stop, barrida.objetivos, alto, parametros["objetivo_r"])
                    if precio > stop and meta is not None:
                        ordenes.append(Orden(j, precio, stop, meta, barrida.rango))
                    break
                alto = max(alto, vela.high)
            j += 1
    return sorted(ordenes)


# ----------------------------------------------------------------- simulación


def salir(
    datos: list[Vela], orden: Orden, largo: int, hasta: int, granularidad: int, a_mercado: bool = False
) -> tuple[int, float, bool] | None:
    """(momento de salida, precio, llegó al objetivo); `None` si no cabe en el tramo o hay un hueco.

    Con una orden pendiente, la vela de entrada solo puede tocar el stop: no se sabe si el máximo fue
    antes de entrar. A mercado (entrada a la apertura) cuenta entera.
    """
    i = orden.indice
    inicio = datos[i].epoch
    if i + largo > len(datos) or inicio + largo * granularidad > hasta:
        return None
    if datos[i + largo - 1].epoch - inicio != (largo - 1) * granularidad:
        return None
    for j in range(i, i + largo):
        vela = datos[j]
        primera = j == i and not a_mercado
        if vela.low <= orden.stop:
            precio = orden.stop if primera or vela.open > orden.stop else vela.open
            return vela.epoch + granularidad, precio, False
        if not primera and vela.high >= orden.objetivo:
            return vela.epoch + granularidad, max(orden.objetivo, vela.open), True
    ultima = datos[i + largo - 1]
    return ultima.epoch + granularidad, ultima.close, False


def _resultado(datos, orden, lado, salida, precio, costes, funding):
    return resultado_r(
        lado, lado * orden.precio, lado * orden.stop, lado * precio, costes,
        funding.suma(datos[orden.indice].epoch, salida),
    )


def operar(
    ordenes: list[tuple[int, Orden]], datos_de: dict, variante: Variante, costes: CostesBinance,
    funding: TablaFunding, largo: int, desde: int, hasta: int, granularidad: int = 300,
) -> list[Operacion]:
    """`ordenes` son (lado, orden); `datos_de[lado]` las velas en sentido de compra de ese lado."""
    operaciones = []
    libre = None
    for lado, orden in sorted(ordenes, key=lambda o: (o[1].indice, -o[0])):
        datos = datos_de[lado]
        epoch = datos[orden.indice].epoch
        if epoch < desde or (libre is not None and epoch < libre):
            continue
        hecho = salir(datos, orden, largo, hasta, granularidad)
        if hecho is None:
            continue
        salida, precio, toca = hecho
        bruto, neto = _resultado(datos, orden, lado, salida, precio, costes, funding)
        operaciones.append(
            Operacion(
                epoch, salida, lado, bruto, neto, toca, variante,
                (orden.precio - orden.stop) / orden.rango, (orden.objetivo - orden.precio) / orden.rango,
            )
        )
        libre = salida
    return operaciones


def sin_solaparse(operaciones: list[Operacion]) -> list[Operacion]:
    """En la selección walk-forward también hay una sola operación abierta a la vez."""
    libre = None
    resultado = []
    for o in sorted(operaciones, key=lambda o: o.epoch):
        if libre is None or o.epoch >= libre:
            resultado.append(o)
            libre = o.salida
    return resultado


def series_azar(
    operaciones: list[Operacion], datos_de: dict, rangos: dict[str, list[tuple[int, float]]],
    lista_ventanas: list, costes: CostesBinance, funding: TablaFunding, hasta: int,
    granularidad: int = 300, repeticiones: int = btc_reglas.REPETICIONES_AZAR, semilla: int = 1,
) -> list[float]:
    """Media de R neta de cada serie que cambia cada operación por una entrada al azar equivalente.

    `rangos[temporalidad]` son (cierre de la vela, rango típico). La alternativa entra a mercado en un
    cierre al azar de la misma ventana, con las mismas distancias en rangos y el mismo sentido.
    """
    if not operaciones:
        return []
    azar = random.Random(semilla)
    epochs = [v.epoch for v in datos_de[1]]
    candidatos = {
        (tf, k): [(m, r) for m, r in lista if v.probar_desde <= m < v.probar_hasta and r]
        for tf, lista in rangos.items()
        for k, v in enumerate(lista_ventanas)
    }
    grupos = []
    for o in operaciones:
        k = next(k for k, v in enumerate(lista_ventanas) if v.probar_desde <= o.epoch < v.probar_hasta)
        datos = datos_de[o.lado]
        largo = btc_reglas.VELAS_MAXIMAS * btc_reglas.TEMPORALIDADES[o.variante.temporalidad] // granularidad
        grupo: list[float] = []
        intentos = 0
        while len(grupo) < ALTERNATIVAS and intentos < 4 * ALTERNATIVAS:
            intentos += 1
            momento, rango = azar.choice(candidatos[(o.variante.temporalidad, k)])
            i = bisect_left(epochs, momento)
            if i >= len(datos) or datos[i].epoch != momento:
                continue
            precio = datos[i].open
            orden = Orden(i, precio, precio - o.stop_rangos * rango, precio + o.meta_rangos * rango, rango)
            hecho = salir(datos, orden, largo, hasta, granularidad, a_mercado=True)
            if hecho:
                grupo.append(_resultado(datos, orden, o.lado, hecho[0], hecho[1], costes, funding)[1])
        grupos.append(grupo or [o.r_neto])
    return [fmean(azar.choice(g) for g in grupos) for _ in range(repeticiones)]


# ----------------------------------------------------------------- orden e informe


def informe(fijas: dict, pasos: list, seleccion, comprobaciones: list) -> str:
    lineas = [
        "# Las entradas de Miguel en BTC (E8.4-b)",
        ("Anticipada y pullback en 1H y 4H, solo entrenamiento y validación (la reserva no se toca). "
         "Reglas en docs/12-btc-binance.md. R neta con comisión, deslizamiento y funding."),
        "",
        "| prueba | variante elegida | operaciones | R neta total |",
        "|---|---|---|---|",
    ]
    for ventana, elegida, ops in pasos:
        lineas.append(
            f"| {btc_reglas._fecha(ventana.probar_desde)} | {elegida.nombre() if elegida else 'no opera'} | "
            f"{len(ops)} | {sum(o.r_neto for o in ops):+.1f} |"
        )
    lineas += ["", btc_reglas.CABECERA, btc_reglas._fila("**selección walk-forward**", seleccion)]
    lineas += [btc_reglas._fila(v.nombre(), m) for v, m in fijas.items()]
    lineas += ["", "**Criterio de DEC-039 fuera de muestra (selección):**"]
    lineas += [f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in comprobaciones]
    cumple = all(ok for _, ok in comprobaciones)
    lineas += ["", f"**Veredicto: la selección {'CUMPLE' if cumple else 'NO cumple'} el criterio fuera de muestra.**"]
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    datos, funding = btc.cargar(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    fechas = limites(config, "binance")
    desde, hasta = fechas["entrenamiento"][0], fechas["validacion"][1]  # La reserva no se toca.
    datos = [v for v in datos if v.epoch < hasta]  # Nada de la reserva llega a las reglas.
    parametros = config["estrategia"]
    datos_de = {1: datos, -1: invertir(datos)}
    epochs = [v.epoch for v in datos]
    menores = {lado: maximos_menores(d, parametros["giro_bajas"]) for lado, d in datos_de.items()}
    lista_ventanas = btc_reglas.ventanas(a_epoch(btc_reglas.INICIO_PRUEBA), hasta)
    rangos: dict[str, list[tuple[int, float]]] = {}
    por_variante: dict[Variante, list[Operacion]] = {}
    for tf, segundos in btc_reglas.TEMPORALIDADES.items():
        velas_tf = [v for v in agrupar(datos, segundos, granularidad) if v.epoch + segundos <= hasta]
        estados = {
            1: list(recorrer(velas_tf, segundos, parametros)),
            -1: list(recorrer(invertir(velas_tf), segundos, parametros)),
        }
        rangos[tf] = [(e.momento, e.rango) for e in estados[1]]
        largo = btc_reglas.VELAS_MAXIMAS * segundos // granularidad
        for entrada in ENTRADAS:
            for objetivo in OBJETIVOS:
                ordenes = []
                for lado, d in datos_de.items():
                    args = (d, epochs, estados[lado], segundos, parametros, objetivo)
                    halladas = (
                        anticipadas(*args) if entrada == "anticipada" else pullbacks(*args, menores[lado])
                    )
                    ordenes += [(lado, o) for o in halladas]
                variante = Variante(tf, entrada, objetivo)
                por_variante[variante] = operar(
                    ordenes, datos_de, variante, costes, funding, largo, desde, hasta, granularidad
                )

    def medir(ops):
        azar = series_azar(ops, datos_de, rangos, lista_ventanas, costes, funding, hasta, granularidad)
        return btc_reglas.medir(ops, azar)

    inicio = lista_ventanas[0].probar_desde
    fijas = {v: medir([o for o in ops if o.epoch >= inicio]) for v, ops in por_variante.items()}
    pasos = btc_reglas.caminar(por_variante, lista_ventanas)
    elegidas = sin_solaparse([o for _, _, ops in pasos for o in ops])
    pasos = [(v, e, [o for o in ops if o in elegidas]) for v, e, ops in pasos]
    seleccion = medir(elegidas)
    comprobaciones = btc_reglas.criterio(seleccion, config, VARIANTES_ANTERIORES + len(por_variante))
    texto = informe(fijas, pasos, seleccion, comprobaciones)
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_entradas.md").write_text(texto, encoding="utf-8")
    return texto
