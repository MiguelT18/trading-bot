"""Medición base en BTC (E8.3): esperanza sin reglas y si la liquidez y la estructura cambian el movimiento."""

import random
from collections.abc import Callable, Sequence
from pathlib import Path
from statistics import NormalDist, fmean, median
from typing import NamedTuple

from nexa.analisis.estructura import invertir, rango_tipico
from nexa.analisis.liquidez import recorrer
from nexa.analisis.medidas import SerieDireccion
from nexa.laboratorio import estadistica
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding, resultado_r
from nexa.laboratorio.tramos import limites
from nexa.mercado import binance, velas
from nexa.mercado.velas import Vela, agrupar

DIA = 86400
QUINCE = 900
HORA = 3600
ALFA = 0.05

# Economía: una entrada cada 4 h, en compra y en venta, sin mirar velas.
PASO = 4 * HORA
STOPS = (2, 4, 8, 16, 32)  # Distancia al stop, en rangos típicos de 5m.
TIEMPOS = (12, 48, 288, 864)  # Velas de 5m máximas: 1 h, 4 h, 1 día y 3 días.
LADOS = (1, -1)

# Movimiento: ¿llega antes a +K rangos típicos de 15m que a -K, en como mucho HORIZONTE velas de 5m?
K = 2  # (supuesto)
HORIZONTE = 96  # 8 h (supuesto)

TENDENCIA = (("1H alcista", "alcista"), ("1H bajista", "bajista"), ("1H lateral", "lateral"))
CERCANIA = (  # Rangos típicos de 15m hasta la zona de liquidez más cercana.
    ("a menos de 1 rango", 0, 1),
    ("a 1-3 rangos", 1, 3),
    ("a 3-10 rangos", 3, 10),
    ("a más de 10 rangos", 10, float("inf")),
)
BARRIDA = (  # Minutos desde la última barrida de 15m.
    ("hace 0-15 min", 0, 15),
    ("hace 15-60 min", 15, 60),
    ("hace 60-240 min", 60, 240),
)
ESTADOS = {"a_favor": "alcista", "en_contra": "bajista", "sin_tendencia": "lateral"}


class Operacion(NamedTuple):
    epoch: int  # Apertura.
    lado: int  # 1 compra, -1 venta.
    stop: int  # En rangos típicos.
    tiempo: int  # Velas máximas.
    r_bruto: float
    r_neto: float  # Con comisión, deslizamiento y funding.
    parada: bool


class FilaEconomia(NamedTuple):
    lado: int
    stop: int
    tiempo: int
    n: int
    parada_pct: float
    r_bruto: float
    bruto_bajo: float  # Límite inferior de la media bruta (bootstrap por días, con corrección).
    r_neto: float
    neto_bajo: float
    positiva: bool  # neto_bajo > 0.


class Momento(NamedTuple):
    """Lo que se sabe al cerrar una vela de 15m y lo que hizo después el precio."""

    epoch: int  # Cierre de la vela de 15m (y entrada a la apertura de la de 5m siguiente).
    tendencia: str  # alcista, bajista o lateral (fuerza F en 1H, DEC-024).
    zona_abajo: float | None  # Rangos hasta la zona de mínimos más cercana por debajo.
    zona_arriba: float | None  # Rangos hasta la zona de máximos más cercana por encima.
    barrida_abajo: int | None  # Minutos desde la última barrida de mínimos.
    barrida_arriba: int | None  # Minutos desde la última barrida de máximos.
    coste_r: float  # Comisión y deslizamiento de ida y vuelta, en múltiplos de K rangos.
    sube: bool | None  # True si llegó antes a +K, False si a -K; None si a ninguno o a los dos en una vela.


class FilaMovimiento(NamedTuple):
    dimension: str
    tramo: str
    n: int
    sube_pct: float
    resto_pct: float
    diferencia: float  # En puntos porcentuales.
    p: float  # Bootstrap por días.
    cambia: bool


# ----------------------------------------------------------------- economía del activo


def simular(
    datos: list[Vela],
    costes: CostesBinance,
    funding: TablaFunding,
    ventana: int,
    desde: int,
    hasta: int,
    granularidad: int = 300,
    paso: int = PASO,
    stops: Sequence[int] = STOPS,
    tiempos: Sequence[int] = TIEMPOS,
    lados: Sequence[int] = LADOS,
) -> list[Operacion]:
    """Entra cada `paso` segundos en [desde, hasta), sin mirar velas, y sale al stop o al tiempo máximo.

    Entra a la apertura. Solo entra si las velas que necesita están en el tramo y sin huecos. Si una
    vela abre más allá del stop, sale a la apertura (peor).
    """
    stops = sorted(stops)
    maximo = max(tiempos)
    resultado = []
    for i in range(ventana, len(datos) - maximo + 1):
        inicio = datos[i].epoch
        if inicio % paso or not desde <= inicio or inicio + maximo * granularidad > hasta:
            continue
        if datos[i + maximo - 1].epoch - inicio != (maximo - 1) * granularidad:
            continue  # Hay un hueco en los datos.
        rango = rango_tipico(datos, i, ventana)
        if not rango:
            continue
        entrada = datos[i].open
        for lado in lados:
            niveles = [entrada - lado * s * rango for s in stops]
            golpes: dict[int, tuple[int, float]] = {}
            cierres: dict[int, float] = {}
            k = 0
            for j in range(i, i + maximo):
                vela = datos[j]
                extremo = vela.low if lado == 1 else vela.high
                while k < len(stops) and (extremo - niveles[k]) * lado <= 0:
                    peor = min if lado == 1 else max
                    golpes[stops[k]] = (j, peor(niveles[k], vela.open))
                    k += 1
                transcurridas = j - i + 1
                if transcurridas in tiempos:
                    cierres[transcurridas] = vela.close
                if k == len(stops) and all(t in cierres or t > transcurridas for t in tiempos):
                    break  # Todo lo que falta sale por stop.
            for s in stops:
                for t in tiempos:
                    golpe = golpes.get(s)
                    if golpe and golpe[0] - i + 1 <= t:
                        j, precio = golpe
                        fin, parada = datos[j].epoch + granularidad, True
                    else:
                        precio, fin, parada = cierres[t], inicio + t * granularidad, False
                    bruto, neto = resultado_r(
                        lado, entrada, niveles[stops.index(s)], precio, costes,
                        funding.suma(inicio, fin),
                    )
                    resultado.append(Operacion(inicio, lado, s, t, bruto, neto, parada))
    return resultado


class _Valor(NamedTuple):
    epoch: int
    r_neto: float  # `estadistica.limite_inferior` lee este campo.


def _limite(ops: list[Operacion], variantes: int, campo: str) -> float:
    return estadistica.limite_inferior(
        [_Valor(o.epoch, getattr(o, campo)) for o in ops], variantes
    )


def resumir(operaciones: list[Operacion]) -> list[FilaEconomia]:
    grupos: dict[tuple[int, int, int], list[Operacion]] = {}
    for o in operaciones:
        grupos.setdefault((o.lado, o.stop, o.tiempo), []).append(o)
    variantes = len(grupos)
    filas = []
    for (lado, stop, tiempo), grupo in sorted(grupos.items(), key=lambda g: (-g[0][0], g[0][1], g[0][2])):
        neto_bajo = _limite(grupo, variantes, "r_neto")
        filas.append(
            FilaEconomia(
                lado, stop, tiempo, len(grupo), 100 * sum(o.parada for o in grupo) / len(grupo),
                fmean(o.r_bruto for o in grupo), _limite(grupo, variantes, "r_bruto"),
                fmean(o.r_neto for o in grupo), neto_bajo, neto_bajo > 0,
            )
        )
    return filas


# ----------------------------------------------------------------- liquidez, estructura y movimiento


def observar(
    datos: list[Vela],
    parametros: dict,
    costes: CostesBinance,
    desde: int,
    hasta: int,
    granularidad: int = 300,
    k: float = K,
    horizonte: int = HORIZONTE,
) -> list[Momento]:
    """Un `Momento` por cada vela de 15m cerrada en [desde, hasta) con su recorrido dentro del tramo.

    Lo que describe el momento solo usa velas cerradas hasta ese cierre; el resultado mira las
    `horizonte` velas de 5m siguientes, que deben caer también antes de `hasta`.
    """
    quince = agrupar(datos, QUINCE, granularidad)
    abajo = list(recorrer(quince, QUINCE, parametros))
    arriba = list(recorrer(invertir(quince), QUINCE, parametros))  # Máximos como mínimos reflejados.
    tendencia = parametros["tendencia"]["1H"]
    serie = SerieDireccion(agrupar(datos, HORA, granularidad), HORA, tendencia["n"], tendencia["umbral"])
    posicion = {v.epoch: i for i, v in enumerate(datos)}
    ventana = parametros["velas_rango"]
    ultima_abajo: int | None = None
    ultima_arriba: int | None = None
    momentos = []
    for m, vela in enumerate(quince):
        estado, reflejo = abajo[m], arriba[m]
        if estado.barrida:
            ultima_abajo = estado.barrida.momento
        if reflejo.barrida:
            ultima_arriba = reflejo.barrida.momento
        cierre = estado.momento
        if m < ventana or not estado.rango or not desde <= cierre:
            continue
        if cierre + horizonte * granularidad > hasta:
            continue
        i = posicion.get(cierre)
        if i is None or i + horizonte > len(datos):
            continue
        if datos[i + horizonte - 1].epoch - cierre != (horizonte - 1) * granularidad:
            continue  # Hueco en los datos.
        if i == 0 or datos[i - 1].epoch != cierre - granularidad:
            continue
        rango = estado.rango
        precio = datos[i - 1].close  # Último precio conocido al cierre: describe el momento.
        entrada = datos[i].open  # El recorrido se mide desde la entrada.
        techo, suelo = entrada + k * rango, entrada - k * rango
        sube = None
        for j in range(i, i + horizonte):
            toca_techo, toca_suelo = datos[j].high >= techo, datos[j].low <= suelo
            if toca_techo or toca_suelo:
                sube = None if toca_techo and toca_suelo else toca_techo
                break
        debajo = [z[0] for z in estado.zonas if z[0] < precio]
        encima = [z[0] for z in reflejo.zonas if z[0] < -precio]
        momentos.append(
            Momento(
                cierre,
                ESTADOS[serie.en(cierre)],
                (precio - max(debajo)) / rango if debajo else None,
                (-precio - max(encima)) / rango if encima else None,
                None if ultima_abajo is None else (cierre - ultima_abajo) // 60,
                None if ultima_arriba is None else (cierre - ultima_arriba) // 60,
                2 * (costes.comision + costes.deslizamiento) * entrada / (k * rango),
                sube,
            )
        )
    return momentos


def _en_tramo(valor, desde, hasta) -> bool:
    return valor is not None and desde <= valor < hasta


def dimensiones() -> list[tuple[str, str, Callable[[Momento], bool]]]:
    """(dimensión, tramo, pertenece) de cada comparación."""
    lista: list[tuple[str, str, Callable[[Momento], bool]]] = []
    for nombre, valor in TENDENCIA:
        lista.append(("tendencia", nombre, lambda m, v=valor: m.tendencia == v))
    for campo, titulo in (("zona_abajo", "zona de mínimos"), ("zona_arriba", "zona de máximos")):
        for nombre, desde, hasta in CERCANIA:
            lista.append(
                (titulo, nombre, lambda m, c=campo, a=desde, b=hasta: _en_tramo(getattr(m, c), a, b))
            )
    for campo, titulo in (("barrida_abajo", "barrida de mínimos"), ("barrida_arriba", "barrida de máximos")):
        for nombre, desde, hasta in BARRIDA:
            lista.append(
                (titulo, nombre, lambda m, c=campo, a=desde, b=hasta: _en_tramo(getattr(m, c), a, b))
            )
    return lista


def diferencia_por_dias(
    momentos: list[Momento], pertenece: Callable[[Momento], bool], repeticiones: int = 300, semilla: int = 1
) -> tuple[float, float, float, int]:
    """Tasa de «sube» dentro y fuera del tramo y valor p de la diferencia (bootstrap por días)."""
    por_dia: dict[int, list[int]] = {}
    for m in momentos:
        if m.sube is None:
            continue
        cuenta = por_dia.setdefault(m.epoch // DIA, [0, 0, 0, 0])
        base = 0 if pertenece(m) else 2
        cuenta[base] += m.sube
        cuenta[base + 1] += 1
    dias = list(por_dia.values())
    k1, n1 = sum(d[0] for d in dias), sum(d[1] for d in dias)
    k2, n2 = sum(d[2] for d in dias), sum(d[3] for d in dias)
    if not n1 or not n2:
        return (k1 / n1 if n1 else 0.0), (k2 / n2 if n2 else 0.0), 1.0, n1
    diferencia = k1 / n1 - k2 / n2
    azar = random.Random(semilla)
    muestras = []
    for _ in range(repeticiones):
        a = b = c = d = 0
        for dia in azar.choices(dias, k=len(dias)):
            a, b, c, d = a + dia[0], b + dia[1], c + dia[2], d + dia[3]
        if b and d:
            muestras.append(a / b - c / d)
    media = fmean(muestras)
    desviacion = (sum((x - media) ** 2 for x in muestras) / (len(muestras) - 1)) ** 0.5
    if desviacion == 0:  # Todos los días iguales: la diferencia no depende del azar de la muestra.
        p = 0.0 if diferencia else 1.0
    else:
        p = 2 * (1 - NormalDist().cdf(abs(diferencia) / desviacion))
    return k1 / n1, k2 / n2, p, n1


def tablas(momentos: list[Momento], repeticiones: int = 300) -> list[FilaMovimiento]:
    comparaciones = dimensiones()
    umbral = ALFA / len(comparaciones)
    filas = []
    for dimension, tramo, pertenece in comparaciones:
        dentro, fuera, p, n = diferencia_por_dias(momentos, pertenece, repeticiones)
        if n == 0:
            continue
        filas.append(
            FilaMovimiento(dimension, tramo, n, 100 * dentro, 100 * fuera, 100 * (dentro - fuera), p, p < umbral)
        )
    return filas


# ----------------------------------------------------------------- informe


def _lado(lado: int) -> str:
    return "compra" if lado == 1 else "venta"


def informe(
    filas: list[FilaEconomia], momentos: list[Momento], movimiento: list[FilaMovimiento], contexto: dict
) -> str:
    variantes = len(filas)
    lineas = [
        "# Medición base en BTC (E8.3)",
        (f"BTCUSDT perpetuo de Binance, velas de 5m del {contexto['desde']} al {contexto['hasta']} (solo "
         f"entrenamiento y validación; la reserva no se toca). Precio de {contexto['precio_inicio']:,.0f} a "
         f"{contexto['precio_fin']:,.0f} USDT. Comisión {100 * contexto['comision']:.3f} % y deslizamiento "
         f"{100 * contexto['deslizamiento']:.3f} % por lado; funding real cada 8 h."),
        "",
        "## 1. Economía del activo: entrar sin mirar velas",
        (f"Una entrada cada 4 h, en compra y en venta, con stop a S rangos típicos de 5m y salida a las T velas "
         f"de 5m. {variantes} variantes (lado × S × T). R neta = resultado con costes / pérdida si salta el stop "
         f"con costes. Límites inferiores: bootstrap por días con corrección por las {variantes} variantes. "
         "Se marca «POSITIVA» si el límite inferior de la R neta es mayor que 0."),
        "",
        "| lado | stop (rangos) | tiempo (velas 5m) | operaciones | paradas % | R bruta | límite bruta | R neta | límite neta | |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in filas:
        lineas.append(
            f"| {_lado(f.lado)} | {f.stop} | {f.tiempo} | {f.n} | {f.parada_pct:.1f} | {f.r_bruto:+.3f} | "
            f"{f.bruto_bajo:+.3f} | {f.r_neto:+.3f} | {f.neto_bajo:+.3f} | {'POSITIVA' if f.positiva else ''} |"
        )
    positivas = [f for f in filas if f.positiva]
    brutas = [f for f in filas if f.bruto_bajo > 0]
    lineas += [
        "",
        (f"**Esperanza bruta distinguible de 0:** {len(brutas)} de {variantes} variantes"
         + (": " + ", ".join(f"{_lado(f.lado)} S{f.stop} T{f.tiempo} ({f.r_bruto:+.3f} R)" for f in brutas)
            if brutas else "")
         + "."),
        (f"**Esperanza neta positiva:** {len(positivas)} de {variantes} variantes"
         + (": " + ", ".join(f"{_lado(f.lado)} S{f.stop} T{f.tiempo} ({f.r_neto:+.3f} R)" for f in positivas)
            if positivas else "")
         + "."),
        "",
    ]
    validos = [m for m in momentos if m.sube is not None]
    sube = sum(m.sube for m in validos)
    coste = median(m.coste_r for m in momentos) if momentos else 0.0
    necesaria = 100 * (1 + coste) / 2
    lineas += [
        "## 2. Liquidez, estructura y movimiento",
        (f"Al cierre de cada vela de 15m: ¿el precio llega antes a +{K} rangos típicos de 15m que a -{K}, en "
         f"{HORIZONTE} velas de 5m (8 h)? {len(momentos)} momentos; {len(validos)} con resultado "
         f"({len(momentos) - len(validos)} sin llegar a ninguno o con los dos en la misma vela). "
         f"Tasa general de «sube primero»: **{100 * sube / len(validos):.2f} %**."),
        (f"Costes de ida y vuelta: mediana de {coste:.3f} veces el recorrido, así que para ganar tras costes "
         f"con un objetivo igual al stop hace falta acertar la dirección en más del **{necesaria:.1f} %** "
         f"(o, en venta, que «sube» baje de {100 - necesaria:.1f} %)."),
        (f"Cada tramo se compara con el resto. Valor p con bootstrap por días (los momentos de un mismo día "
         f"se solapan) y corrección de Bonferroni: se marca si p < {ALFA}/{len(movimiento)}."),
        "",
        "| dimensión | tramo | momentos | sube % | resto % | diferencia (puntos) | p | cambia |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for f in movimiento:
        lineas.append(
            f"| {f.dimension} | {f.tramo} | {f.n} | {f.sube_pct:.2f} | {f.resto_pct:.2f} | {f.diferencia:+.2f} | "
            f"{f.p:.4f} | {'SÍ' if f.cambia else 'no'} |"
        )
    cambios = [f for f in movimiento if f.cambia]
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


def cargar(raiz: Path, config: dict) -> tuple[list[Vela], TablaFunding]:
    datos = config["binance"]
    ruta = velas.ruta_historico(raiz, datos["simbolo"], datos["granularidad"])
    ruta_funding = binance.ruta_funding(raiz, datos["simbolo"])
    if not ruta.exists() or not ruta_funding.exists():
        raise SystemExit("No hay datos de Binance. Ejecuta antes: python -m nexa descargar-binance")
    return velas.cargar(ruta), TablaFunding(binance.cargar_funding(ruta_funding))


def ejecutar(raiz: Path, config: dict) -> str:
    datos, funding = cargar(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    fechas = limites(config, "binance")
    desde, hasta = fechas["entrenamiento"][0], fechas["validacion"][1]  # La reserva no se toca.
    granularidad = ajustes["granularidad"]
    tramo = [v for v in datos if desde <= v.epoch < hasta]
    if not tramo:
        raise SystemExit("No hay velas de BTC en entrenamiento y validación.")
    parametros = config["estrategia"]
    operaciones = simular(datos, costes, funding, parametros["velas_rango"], desde, hasta, granularidad)
    momentos = observar(datos, parametros, costes, desde, hasta, granularidad)
    contexto = {
        "desde": velas_fecha(tramo[0].epoch),
        "hasta": velas_fecha(tramo[-1].epoch),
        "precio_inicio": tramo[0].open,
        "precio_fin": tramo[-1].close,
        "comision": costes.comision,
        "deslizamiento": costes.deslizamiento,
    }
    texto = informe(resumir(operaciones), momentos, tablas(momentos), contexto)
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc.md").write_text(texto, encoding="utf-8")
    return texto


def velas_fecha(epoch: int) -> str:
    from datetime import UTC, datetime

    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%d")
