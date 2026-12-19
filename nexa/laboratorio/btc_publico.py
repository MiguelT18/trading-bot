"""La señal del público en 4H (E8.12): comprar cuando la mayoría está muy corta, contra el azar."""

from pathlib import Path

from nexa.analisis.estructura import rango_tipico
from nexa.laboratorio import btc_datos, btc_reglas
from nexa.laboratorio.btc_datos import Hora
from nexa.laboratorio.btc_ia import Punto
from nexa.laboratorio.costes_binance import CostesBinance, TablaFunding
from nexa.laboratorio.tramos import limites
from nexa.mercado.velas import Vela, agrupar

CUATRO_HORAS = 14400
PERCENTIL_MAXIMO = 0.2  # Ratio de cuentas en el 20 % más bajo de sus 30 días.
STOP = 2  # Rangos típicos de 4H; el objetivo, el mismo recorrido (1R).
VELAS_MAXIMAS = 24  # 4 días.
VARIANTES_PREVIAS = 62  # E8.3 a E8.11: el umbral contra el azar es el 99 %.
VARIANTE = btc_reglas.Variante("4H", "público corto", STOP)


def senales(horas: list[Hora]) -> list[tuple[int, int]]:
    """Compra en cada cierre de vela de 4H con el percentil del ratio de cuentas por debajo del límite."""
    resultado = []
    for h in horas:
        percentil = h.rasgos.get("pct_cuentas")
        if h.epoch % CUATRO_HORAS == 0 and percentil is not None and percentil < PERCENTIL_MAXIMO:
            resultado.append((h.epoch, 1))
    return resultado


def puntos(datos: list[Vela], ventana: int, granularidad: int = 300) -> list[Punto]:
    """Rango típico de 4H al cierre de cada vela."""
    velas = agrupar(datos, CUATRO_HORAS, granularidad)
    return [Punto(v.epoch + CUATRO_HORAS, rango_tipico(velas, m + 1, ventana)) for m, v in enumerate(velas)]


def por_anio(operaciones: list[btc_reglas.Operacion]) -> list[tuple[str, int, float]]:
    grupos: dict[str, list[float]] = {}
    for o in operaciones:
        grupos.setdefault(btc_reglas._fecha(o.epoch)[:4], []).append(o.r_neto)
    return [(anio, len(v), sum(v)) for anio, v in sorted(grupos.items())]


def informe(metricas: btc_reglas.Metricas, comprobaciones: list, operaciones: list, contexto: dict) -> str:
    cumple = all(ok for _, ok in comprobaciones)
    lineas = [
        "# La señal del público en 4H (E8.12)",
        (f"Del {contexto['desde']} al {contexto['hasta']} (la reserva no se toca). Reglas en "
         "docs/12-btc-binance.md. Una variante; R neta con comisión, deslizamiento y funding."),
        "",
        btc_reglas.CABECERA,
        btc_reglas._fila(VARIANTE.nombre(), metricas),
        "",
        "| año | operaciones | R neta total |",
        "|---|---|---|",
    ]
    lineas += [f"| {a} | {n} | {total:+.1f} |" for a, n, total in por_anio(operaciones)]
    lineas += ["", "**Criterio de DEC-039:**"]
    lineas += [f"- {'cumple' if ok else 'NO cumple'}: {texto}" for texto, ok in comprobaciones]
    lineas += ["", ("**Veredicto: CUMPLE el criterio en entrenamiento y validación.** No demuestra rentabilidad: la "
                    "señal se descubrió en estos datos." if cumple else
                    "**Veredicto: NO cumple el criterio. Se cierra BTC (DEC-052).**")]
    return "\n".join(lineas) + "\n"


def ejecutar(raiz: Path, config: dict) -> str:
    datos, metricas, cobros, calendario = btc_datos.cargar_todo(raiz, config)
    ajustes = config["binance"]
    costes = CostesBinance(ajustes["comision"], ajustes["deslizamiento"])
    granularidad = ajustes["granularidad"]
    fechas = limites(config, "binance")
    hasta = fechas["validacion"][1]
    # Nada de la reserva llega al cálculo.
    datos = [v for v in datos if v.epoch < hasta]
    metricas = [m for m in metricas if m.epoch < hasta]
    cobros = [c for c in cobros if c.epoch < hasta]
    desde = max(fechas["entrenamiento"][0], metricas[0].epoch + btc_datos.VENTANA_PERCENTIL * btc_datos.HORA)
    parametros = config["estrategia"]
    horas = btc_datos.observar(datos, metricas, cobros, calendario, parametros, costes, desde, hasta, granularidad)
    tabla = btc_reglas.resultados(
        datos, puntos(datos, parametros["velas_rango"], granularidad), CUATRO_HORAS, costes, TablaFunding(cobros),
        desde, hasta, granularidad, (STOP,), 1, VELAS_MAXIMAS,
    )
    operaciones = btc_reglas.operar(senales(horas), tabla, VARIANTE)
    ventanas = btc_reglas.ventanas(desde, hasta, 0, 3)
    medidas = btc_reglas.medir(operaciones, btc_reglas.series_azar(operaciones, {"4H": tabla}, ventanas))
    comprobaciones = btc_reglas.criterio(medidas, config, VARIANTES_PREVIAS + 1)
    texto = informe(medidas, comprobaciones, operaciones,
                    {"desde": btc_reglas._fecha(desde), "hasta": btc_reglas._fecha(hasta)})
    destino = raiz / "datos" / "resultados"
    destino.mkdir(parents=True, exist_ok=True)
    (destino / "btc_publico.md").write_text(texto, encoding="utf-8")
    return texto
