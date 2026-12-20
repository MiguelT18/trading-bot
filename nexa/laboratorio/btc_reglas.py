"""Reglas de liquidez en BTC en 1H y 4H (E8.4): walk-forward en R, contra el azar y con el criterio de DEC-039."""

import random
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import NamedTuple

from nexa.analisis.estructura import invertir
from nexa.analisis.liquidez import Estado, recorrer
from nexa.laboratorio import btc, estadistica
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding, resultado_r
from nexa.laboratorio.tramos import a_epoch, limites
from nexa.mercado.velas import Vela, agrupar

TEMPORALIDADES = {"1H": 3600, "4H": 14400}
IDEAS = ("giro", "continuacion", "ruptura")
STOPS = (1, 2)  # En rangos típicos de la temporalidad.
OBJETIVO_R = 2
VELAS_MAXIMAS = 24  # Velas de la temporalidad.
CERCA = 1.0  # Rangos típicos: zona «a menos de 1 rango» para la ruptura.
INICIO_PRUEBA = "2021-01-01"
MESES_ELEGIR = 12
MESES_PROBAR = 3
MINIMO_ELEGIR = 20  # Operaciones cerradas para poder elegir una variante.
REPETICIONES_AZAR = 200
VARIANTES_ANTERIORES = 40  # Las de la economía (E8.3): cuentan para el umbral contra el azar.


class Variante(NamedTuple):
    temporalidad: str
    idea: str
    stop: int

    def nombre(self) -> str:
        return f"{self.temporalidad} {self.idea} stop {self.stop}"


class Resultado(NamedTuple):
    salida: int  # Momento de salida (cierre de la vela de 5m).
    r_bruto: float
    r_neto: float
    objetivo: bool  # Salió por el objetivo.


class Operacion(NamedTuple):
    epoch: int  # Entrada.
    salida: int
    lado: int
    r_bruto: float
    r_neto: float
    objetivo: bool
    variante: Variante


class Ventana(NamedTuple):
    elegir_desde: int
    probar_desde: int
    probar_hasta: int


class Metricas(NamedTuple):
    n: int
    aciertos_pct: float  # Operaciones con R neta mayor que 0.
    r_bruto: float  # Media.
    r_neto: float  # Media.
    total: float  # Suma de R neta.
    caida: float  # Caída máxima de la curva de R neta.
    factor: float  # Total / caída.
    limite: float  # Límite inferior del intervalo bootstrap del 90 % de la media (por días).
    supera_azar: float  # % de series al azar con media menor.


def variantes() -> list[Variante]:
    return [Variante(t, i, s) for t in TEMPORALIDADES for i in IDEAS for s in STOPS]


# ----------------------------------------------------------------- operaciones posibles


def resultados(
    datos: list[Vela],
    estados: list[Estado],
    granularidad_tf: int,
    costes: CostesBinance,
    funding: TablaFunding,
    desde: int,
    hasta: int,
    granularidad: int = 300,
    stops: Sequence[int] = STOPS,
    objetivo_r: float = OBJETIVO_R,
    velas_maximas: int = VELAS_MAXIMAS,
) -> dict[tuple[int, int, int], Resultado]:
    """Resultado de entrar al cierre de cada vela de la temporalidad, en los dos sentidos y con cada stop.

    Clave: (momento de entrada, lado, stop). La distancia al stop sale del rango típico conocido al
    cierre. Solo entra si toda la operación posible cabe en [desde, hasta) y no hay huecos.
    """
    posicion = {v.epoch: i for i, v in enumerate(datos)}
    largo = velas_maximas * granularidad_tf // granularidad
    tabla: dict[tuple[int, int, int], Resultado] = {}
    for estado in estados:
        entrada_en, rango = estado.momento, estado.rango
        if not rango or entrada_en < desde or entrada_en + velas_maximas * granularidad_tf > hasta:
            continue
        i = posicion.get(entrada_en)
        if i is None or i + largo > len(datos):
            continue
        if datos[i + largo - 1].epoch - entrada_en != (largo - 1) * granularidad:
            continue  # Hueco en los datos.
        entrada = datos[i].open
        for lado in (1, -1):
            for s in stops:
                stop = entrada - lado * s * rango
                meta = entrada + lado * objetivo_r * s * rango
                salida, precio, toca_meta = datos[i + largo - 1].epoch + granularidad, datos[i + largo - 1].close, False
                for j in range(i, i + largo):
                    vela = datos[j]
                    peor, mejor = (vela.low, vela.high) if lado == 1 else (vela.high, vela.low)
                    if (peor - stop) * lado <= 0:  # Ante la duda, el stop primero.
                        precio = stop if (vela.open - stop) * lado > 0 else vela.open
                        salida = vela.epoch + granularidad
                        break
                    if (mejor - meta) * lado >= 0:
                        precio = meta if (meta - vela.open) * lado > 0 else vela.open
                        salida, toca_meta = vela.epoch + granularidad, True
                        break
                bruto, neto = resultado_r(lado, entrada, stop, precio, costes, funding.suma(entrada_en, salida))
                tabla[(entrada_en, lado, s)] = Resultado(salida, bruto, neto, toca_meta)
    return tabla


# ----------------------------------------------------------------- señales


def senales(
    velas_tf: list[Vela], abajo: list[Estado], arriba: list[Estado], idea: str, cerca: float = CERCA
) -> list[tuple[int, int]]:
    """(momento de entrada, lado) de cada señal: solo usa lo conocido al cierre de la vela."""
    resultado = []
    for vela, estado, reflejo in zip(velas_tf, abajo, arriba, strict=True):
        lados = set()
        if idea in ("giro", "continuacion"):
            signo = 1 if idea == "giro" else -1
            if estado.barrida:
                lados.add(signo)  # Barrida de mínimos: giro compra, continuación vende.
            if reflejo.barrida:
                lados.add(-signo)
        elif idea == "ruptura":
            if not estado.rango:
                continue
            encima = [z[0] for z in reflejo.zonas if z[0] < -vela.close]
            debajo = [z[0] for z in estado.zonas if z[0] < vela.close]
            if encima and (-vela.close - max(encima)) / estado.rango < cerca:
                lados.add(1)
            if debajo and (vela.close - max(debajo)) / estado.rango < cerca:
                lados.add(-1)
        else:
            raise ValueError(f"Idea desconocida: {idea}")
        if len(lados) == 1:
            resultado.append((estado.momento, lados.pop()))
    return resultado


def operar(
    lista: list[tuple[int, int]], tabla: dict[tuple[int, int, int], Resultado], variante: Variante
) -> list[Operacion]:
    """Una operación abierta a la vez: las señales mientras hay una abierta se ignoran."""
    operaciones = []
    libre_desde = None
    for epoch, lado in lista:
        if libre_desde is not None and epoch < libre_desde:
            continue
        hecho = tabla.get((epoch, lado, variante.stop))
        if hecho is None:
            continue
        operaciones.append(Operacion(epoch, hecho.salida, lado, hecho.r_bruto, hecho.r_neto, hecho.objetivo, variante))
        libre_desde = hecho.salida
    return operaciones


# ----------------------------------------------------------------- walk-forward


def _sumar_meses(epoch: int, meses: int) -> int:
    fecha = datetime.fromtimestamp(epoch, UTC)
    total = fecha.year * 12 + fecha.month - 1 + meses
    return int(datetime(total // 12, total % 12 + 1, 1, tzinfo=UTC).timestamp())


def ventanas(
    inicio_prueba: int, fin: int, meses_elegir: int = MESES_ELEGIR, meses_probar: int = MESES_PROBAR
) -> list[Ventana]:
    resultado = []
    probar = inicio_prueba
    while probar < fin:
        resultado.append(
            Ventana(_sumar_meses(probar, -meses_elegir), probar, min(_sumar_meses(probar, meses_probar), fin))
        )
        probar = _sumar_meses(probar, meses_probar)
    return resultado


def elegir(
    por_variante: dict[Variante, list[Operacion]], ventana: Ventana, minimo: int = MINIMO_ELEGIR
) -> Variante | None:
    """La variante con mejor R neta media en el periodo de elección, solo con operaciones ya cerradas."""
    mejor, mejor_media = None, 0.0
    for variante, ops in por_variante.items():
        cerradas = [
            o.r_neto for o in ops if ventana.elegir_desde <= o.epoch and o.salida <= ventana.probar_desde
        ]
        if len(cerradas) >= minimo and fmean(cerradas) > mejor_media:
            mejor, mejor_media = variante, fmean(cerradas)
    return mejor


def caminar(
    por_variante: dict[Variante, list[Operacion]], lista_ventanas: list[Ventana]
) -> list[tuple[Ventana, Variante | None, list[Operacion]]]:
    pasos = []
    for ventana in lista_ventanas:
        elegida = elegir(por_variante, ventana)
        probadas = [
            o for o in por_variante.get(elegida, []) if ventana.probar_desde <= o.epoch < ventana.probar_hasta
        ]
        pasos.append((ventana, elegida, probadas))
    return pasos


# ----------------------------------------------------------------- métricas y azar


def caida_maxima(operaciones: list[Operacion]) -> float:
    pico = acumulado = caida = 0.0
    for o in sorted(operaciones, key=lambda o: o.salida):
        acumulado += o.r_neto
        pico = max(pico, acumulado)
        caida = max(caida, pico - acumulado)
    return caida


class _Valor(NamedTuple):
    epoch: int
    r_neto: float


def series_azar(
    operaciones: list[Operacion],
    tablas: dict[str, dict[tuple[int, int, int], Resultado]],
    lista_ventanas: list[Ventana],
    repeticiones: int = REPETICIONES_AZAR,
    semilla: int = 1,
) -> list[float]:
    """Media de R neta de cada serie al azar: cada operación se cambia por otra con el mismo sentido,
    temporalidad y stop, que entra en una vela al azar de su misma ventana de prueba."""
    bolsas: dict[tuple[str, int, int, int], list[float]] = {}
    for tf, tabla in tablas.items():
        for (epoch, lado, stop), hecho in tabla.items():
            for k, v in enumerate(lista_ventanas):
                if v.probar_desde <= epoch < v.probar_hasta:
                    bolsas.setdefault((tf, lado, stop, k), []).append(hecho.r_neto)
                    break
    claves = []
    for o in operaciones:
        k = next(k for k, v in enumerate(lista_ventanas) if v.probar_desde <= o.epoch < v.probar_hasta)
        claves.append((o.variante.temporalidad, o.lado, o.variante.stop, k))
    azar = random.Random(semilla)
    return [fmean(azar.choice(bolsas[c]) for c in claves) for _ in range(repeticiones)] if claves else []


def medir(operaciones: list[Operacion], azar: list[float]) -> Metricas:
    if not operaciones:
        return Metricas(0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, float("-inf"), 0.0)
    total = sum(o.r_neto for o in operaciones)
    caida = caida_maxima(operaciones)
    media = total / len(operaciones)
    return Metricas(
        len(operaciones),
        100 * sum(o.r_neto > 0 for o in operaciones) / len(operaciones),
        fmean(o.r_bruto for o in operaciones),
        media,
        total,
        caida,
        total / caida if caida else (float("inf") if total > 0 else 0.0),
        estadistica.limite_inferior([_Valor(o.epoch, o.r_neto) for o in operaciones]),
        100 * sum(a < media for a in azar) / len(azar) if azar else 0.0,
    )


def criterio(metricas: Metricas, config: dict, numero_variantes: int) -> list[tuple[str, bool]]:
    """Las condiciones de DEC-039 que se pueden medir fuera de muestra (la reserva sigue cerrada)."""
    umbrales = config["backtest"]
    supera = (
        umbrales["supera_azar_pct_muchas_variantes"]
        if numero_variantes > umbrales["variantes_para_umbral_alto"]
        else umbrales["supera_azar_pct"]
    )
    return [
        ("R neta total mayor que 0", metricas.total > 0),
        ("límite inferior del bootstrap (90 %) mayor que 0", metricas.limite > 0),
        (f"supera al {supera} % de las series al azar", metricas.supera_azar >= supera),
        (f"al menos {umbrales['minimo_operaciones_fuera']} operaciones", metricas.n >= umbrales["minimo_operaciones_fuera"]),
        (f"caída máxima de {umbrales['caida_maxima_r']}R o menos", metricas.caida <= umbrales["caida_maxima_r"]),
        (
            f"factor de recuperación de {umbrales['factor_recuperacion_minimo']} o más",
            metricas.factor >= umbrales["factor_recuperacion_minimo"],
        ),
    ]


# ----------------------------------------------------------------- informe


def _fecha(epoch: int) -> str:
    return datetime.fromtimestamp(epoch, UTC).strftime("%Y-%m-%d")


def _fila(nombre: str, m: Metricas) -> str:
    return (
        f"| {nombre} | {m.n} | {m.aciertos_pct:.1f} | {m.r_bruto:+.3f} | {m.r_neto:+.3f} | {m.total:+.1f} | "
        f"{m.caida:.1f} | {m.factor:.2f} | {m.limite:+.3f} | {m.supera_azar:.1f} |"
    )


CABECERA = (
    "| variante | operaciones | aciertos % | R bruta media | R neta media | R neta total | caída (R) | "
    "factor recup. | límite 90 % | supera azar % |\n|---|---|---|---|---|---|---|---|---|---|"
)


def informe(
    fijas: dict[Variante, Metricas],
    pasos: list[tuple[Ventana, Variante | None, list[Operacion]]],
    seleccion: Metricas,
    comprobaciones: list[tuple[str, bool]],
    contexto: dict,
) -> str:
    n = len(fijas)
    lineas = [
        "# Reglas de BTC en 1H y 4H (E8.4)",
        (f"BTCUSDT perpetuo, fuera de muestra del {contexto['desde']} al {contexto['hasta']} (solo entrenamiento "
         f"y validación; la reserva no se toca). {n} variantes: temporalidad × idea × stop (en rangos típicos), "
         f"objetivo {OBJETIVO_R}R, salida a las {VELAS_MAXIMAS} velas, una operación a la vez. R neta con "
         "comisión, deslizamiento y funding. Azar: misma ventana, sentido, stop y objetivo, entrada al azar; "
         f"{REPETICIONES_AZAR} series."),
        "",
        "## Walk-forward",
        (f"Elige con los {MESES_ELEGIR} meses anteriores (mejor R neta media, al menos {MINIMO_ELEGIR} operaciones "
         f"cerradas y media mayor que 0), prueba {MESES_PROBAR} meses y avanza."),
        "",
        "| prueba | variante elegida | operaciones | R neta total |",
        "|---|---|---|---|",
    ]
    for ventana, elegida, ops in pasos:
        lineas.append(
            f"| {_fecha(ventana.probar_desde)} a {_fecha(ventana.probar_hasta)} | "
            f"{elegida.nombre() if elegida else 'no opera'} | {len(ops)} | {sum(o.r_neto for o in ops):+.1f} |"
        )
    lineas += ["", CABECERA, _fila("**selección walk-forward**", seleccion), "", "**Criterio de DEC-039 fuera de muestra:**"]
    lineas += [f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in comprobaciones]
    cumple = all(ok for _, ok in comprobaciones)
    lineas += [
        "",
        ("**Veredicto: la selección walk-forward CUMPLE el criterio fuera de muestra.** Falta la reserva (una vez)."
         if cumple else "**Veredicto: la selección walk-forward NO cumple el criterio fuera de muestra.**"),
        "",
        "## Cada variante fija en todo el periodo",
        (f"Referencia: son {n} miradas a los mismos datos, así que una puede pasar por suerte; lo que cuenta es la "
         "selección walk-forward."),
        "",
        CABECERA,
    ]
    lineas += [_fila(v.nombre(), m) for v, m in fijas.items()]
    return "\n".join(lineas) + "\n"


# ----------------------------------------------------------------- orden


def ejecutar(raiz: Path, config: dict) -> str:
    datos, funding = btc.cargar(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    fechas = limites(config, "binance")
    desde, hasta = fechas["entrenamiento"][0], fechas["validacion"][1]  # La reserva no se toca.
    parametros = config["estrategia"]
    lista_ventanas = ventanas(a_epoch(INICIO_PRUEBA), hasta)
    tablas: dict[str, dict[tuple[int, int, int], Resultado]] = {}
    por_variante: dict[Variante, list[Operacion]] = {}
    for tf, segundos in TEMPORALIDADES.items():
        velas_tf = [v for v in agrupar(datos, segundos, granularidad) if v.epoch + segundos <= hasta]
        abajo = list(recorrer(velas_tf, segundos, parametros))
        arriba = list(recorrer(invertir(velas_tf), segundos, parametros))
        tablas[tf] = resultados(datos, abajo, segundos, costes, funding, desde, hasta, granularidad)
        for idea in IDEAS:
            lista = senales(velas_tf, abajo, arriba, idea)
            for s in STOPS:
                variante = Variante(tf, idea, s)
                por_variante[variante] = operar(lista, tablas[tf], variante)
    inicio = lista_ventanas[0].probar_desde
    fijas = {}
    for variante, ops in por_variante.items():
        fuera = [o for o in ops if inicio <= o.epoch < hasta]
        fijas[variante] = medir(fuera, series_azar(fuera, tablas, lista_ventanas))
    pasos = caminar(por_variante, lista_ventanas)
    elegidas = [o for _, _, ops in pasos for o in ops]
    seleccion = medir(elegidas, series_azar(elegidas, tablas, lista_ventanas))
    comprobaciones = criterio(seleccion, config, len(por_variante) + VARIANTES_ANTERIORES)
    texto = informe(fijas, pasos, seleccion, comprobaciones, {"desde": _fecha(inicio), "hasta": _fecha(hasta)})
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_reglas.md").write_text(texto, encoding="utf-8")
    return texto
