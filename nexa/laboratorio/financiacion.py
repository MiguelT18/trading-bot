"""Cobrar la financiación (E10.1): contado comprado y perpetuo vendido por la misma cantidad."""

import json
import math
import statistics
from collections.abc import Callable
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from typing import NamedTuple

from nexa.laboratorio.costes_binance import TablaFunding
from nexa.mercado import binance, velas
from nexa.mercado import binance_financiacion as datos_binance
from nexa.mercado.binance import Funding
from nexa.mercado.velas import Vela

VELA = 8 * 3600
# Fijos en el código: cambiar `config.yaml` no basta para mirar la confirmación.
FIN_DESCUBRIMIENTO = "2024-12"
CONFIRMACION = ("2025-01", "2026-11")
MARCA = "confirmacion_financiacion_usada.json"
PREFIJO_CONFIRMACION = "confirmacion_financiacion"
HUECO_MAXIMO = 24 * 3600  # En el descubrimiento no hay ninguno.


class Costes(NamedTuple):
    contado: float  # Comisión por lado, fracción del nominal.
    futuros: float
    deslizamiento: float  # Fracción del precio por lado y por pata.


class Resultado(NamedTuple):
    curva: list[tuple[int, float]]  # (momento, capital); empieza en 1.
    financiacion: float
    comisiones: float
    deslizamiento: float
    reequilibrios: int
    mayor_subida: float  # Del perpetuo dentro de una vela, frente a su apertura.

    @property
    def base(self) -> float:
        """Lo que no explican financiación ni costes: la diferencia entre contado y futuros."""
        return self.curva[-1][1] - 1 - self.financiacion + self.comisiones + self.deslizamiento


def simular(
    contado: list[Vela], perpetuo: list[Vela], cobros: list[Funding], costes: Costes, desbalance: float
) -> Resultado:
    """Un mercado con capital 1. Solo se usan los momentos con vela en las dos series."""
    futuros = {v.epoch: v for v in perpetuo}
    pares = [(s, futuros[s.epoch]) for s in contado if s.epoch in futuros]
    tabla = TablaFunding(cobros)
    comisiones = deslizado = financiacion = 0.0

    def pagar(cantidad: float, s: float, f: float) -> float:
        nonlocal comisiones, deslizado
        comision = cantidad * (s * costes.contado + f * costes.futuros)
        desliz = cantidad * (s + f) * costes.deslizamiento
        comisiones += comision
        deslizado += desliz
        return comision + desliz

    primero_s, primero_f = pares[0]
    antes, precio = primero_s.epoch, primero_f.open
    cantidad = 0.5 / primero_s.open
    garantia = 1 - cantidad * primero_s.open - pagar(cantidad, primero_s.open, primero_f.open)
    curva = [(antes, 1.0)]
    reequilibrios, mayor = 0, 0.0
    for i, (s, f) in enumerate(pares):
        cierre = s.epoch + VELA
        cobro = tabla.suma(antes, cierre) * cantidad * f.close
        financiacion += cobro
        garantia += cobro - cantidad * (f.close - precio)
        antes, precio = cierre, f.close
        mayor = max(mayor, f.high / f.open - 1)
        valor = cantidad * s.close
        if i == len(pares) - 1:
            garantia -= pagar(cantidad, s.close, f.close)
        elif abs(valor - garantia) > desbalance * (valor + garantia) / 2:
            total = valor + garantia
            nueva = total / (2 * s.close)
            coste = pagar(abs(nueva - cantidad), s.close, f.close)
            cantidad = nueva
            garantia = total - cantidad * s.close - coste
            reequilibrios += 1
        curva.append((cierre, cantidad * s.close + garantia))
    return Resultado(curva, financiacion, comisiones, deslizado, reequilibrios, mayor)


def combinar(curvas: list[list[tuple[int, float]]]) -> list[tuple[int, float]]:
    """Cartera con el capital repartido a partes iguales y sin pasar dinero entre mercados."""
    valores = [dict(c) for c in curvas]
    ultimos = [1.0] * len(curvas)
    resultado = []
    for momento in sorted(set().union(*valores)):
        ultimos = [v.get(momento, u) for v, u in zip(valores, ultimos, strict=True)]
        resultado.append((momento, sum(ultimos) / len(ultimos)))
    return resultado


def _por(curva: list[tuple[int, float]], clave) -> list[tuple[object, float]]:
    """Rendimiento de cada periodo, según el último capital que cae en él."""
    finales: dict[object, float] = {}
    for momento, capital in curva[1:]:
        finales[clave(datetime.fromtimestamp(momento - 1, UTC))] = capital  # Las 00:00 cierran el día anterior.
    anterior, resultado = curva[0][1], []
    for periodo, capital in finales.items():
        resultado.append((periodo, capital / anterior - 1))
        anterior = capital
    return resultado


def medidas(curva: list[tuple[int, float]]) -> dict:
    diarios = [r for _, r in _por(curva, lambda d: d.date())]
    trimestres = [r for _, r in _por(curva, lambda d: (d.year, (d.month - 1) // 3 + 1))]
    anios = (curva[-1][0] - curva[0][0]) / (365.25 * 86400)
    cima, caida = curva[0][1], 0.0
    for _, capital in curva:
        cima = max(cima, capital)
        caida = max(caida, 1 - capital / cima)
    desviacion = statistics.stdev(diarios) if len(diarios) > 1 else 0.0
    return {
        "anual": curva[-1][1] ** (1 / anios) - 1,
        "sharpe": statistics.mean(diarios) / desviacion * math.sqrt(365) if desviacion else 0.0,
        "caida": caida,
        "trimestres": sum(r > 0 for r in trimestres) / len(trimestres),
        "positivos": sum(r > 0 for r in trimestres),
        "numero": len(trimestres),
        "por_anio": _por(curva, lambda d: d.year),
    }


def veredicto(m: dict, criterio: dict) -> list[tuple[str, str, str, bool]]:
    """(criterio, resultado, exigido, cumple) de las cuatro condiciones."""
    return [
        ("Rentabilidad anual", f"{m['anual']:.2%}", f"al menos {criterio['minimo_anual']:.0%}",
         m["anual"] >= criterio["minimo_anual"]),
        ("Sharpe", f"{m['sharpe']:.2f}", f"al menos {criterio['minimo_sharpe']:.2f}",
         m["sharpe"] >= criterio["minimo_sharpe"]),
        ("Peor caída", f"{m['caida']:.2%}", f"como mucho {criterio['maxima_caida']:.0%}",
         m["caida"] <= criterio["maxima_caida"]),
        ("Trimestres positivos", f"{m['positivos']} de {m['numero']}", f"al menos {criterio['minimo_trimestres']:.0%}",
         m["trimestres"] >= criterio["minimo_trimestres"]),
    ]


def informe(
    resultados: dict[str, Resultado],
    config: dict,
    titulo: str = "E10.1 · Financiación de futuros de cripto (descubrimiento)",
    meses: tuple[str, str] | None = None,
    frase: str | None = None,
) -> str:
    cartera = medidas(combinar([r.curva for r in resultados.values()]))
    filas = veredicto(cartera, config)
    aprueba = all(f[3] for f in filas)
    desde, hasta = meses or (config["desde"], config["hasta"])
    frase = frase or f"**{'APRUEBA' if aprueba else 'NO APRUEBA'}.**"
    lineas = [
        f"# {titulo}",
        "",
        f"Del {desde} al {hasta}. Variantes: 1. {frase}",
        "",
        "| Criterio | Resultado | Exigido | ¿Cumple? |",
        "|---|---|---|---|",
        *(f"| {n} | {r} | {e} | {'sí' if c else 'no'} |" for n, r, e, c in filas),
        "",
        "Rentabilidad por año: " + ", ".join(f"{a} {r:+.2%}" for a, r in cartera["por_anio"]) + ".",
        "",
        "## Por mercado (sobre el capital de cada uno, en todo el periodo)",
        "",
        "| Mercado | Anual | Financiación | Comisiones | Deslizamiento | Base | Reequilibrios | Mayor subida en 8 h |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for simbolo, r in resultados.items():
        lineas.append(
            f"| {simbolo} | {medidas(r.curva)['anual']:.2%} | {r.financiacion:+.2%} | {-r.comisiones:+.2%} "
            f"| {-r.deslizamiento:+.2%} | {r.base:+.2%} | {r.reequilibrios} | {r.mayor_subida:.1%} |"
        )
    return "\n".join(lineas) + "\n"


def _limites(desde: str, hasta: str) -> tuple[int, int]:
    """Del primer instante del mes `desde` al primero posterior al mes `hasta`."""
    inicio = datos_binance.periodo(desde, desde)[0]
    anio, mes = datos_binance.periodo(hasta, hasta)[0]
    return (
        int(datetime(*inicio, 1, tzinfo=UTC).timestamp()),
        int(datetime(anio + mes // 12, mes % 12 + 1, 1, tzinfo=UTC).timestamp()),
    )


def exigir_descubrimiento(datos: dict) -> None:
    if datos["hasta"] > FIN_DESCUBRIMIENTO:
        raise SystemExit(
            f"`financiacion.hasta` pasa de {FIN_DESCUBRIMIENTO}: eso es la confirmación, que solo se abre con "
            "`python -m nexa financiacion-confirmacion --abrir-confirmacion` y el permiso de Miguel."
        )


def _series(raiz: Path, simbolo: str, desde: int, hasta: int, prefijo: str) -> tuple[list, list, list]:
    """Contado, perpetuo y cobros entre `desde` y `hasta`; lo demás no entra aunque el archivo lo tenga."""
    archivos = {t: datos_binance.ruta(raiz, simbolo, t, prefijo) for t in datos_binance.TIPOS}
    if not all(a.exists() for a in archivos.values()):
        raise SystemExit("Faltan datos: ejecuta `python -m nexa descargar-financiacion`.")
    contado, perpetuo = (
        [v for v in velas.cargar(archivos[t]) if desde <= v.epoch < hasta] for t in ("contado", "perpetuo")
    )
    cobros = [c for c in binance.cargar_funding(archivos["cobros"]) if desde <= c.epoch < hasta]
    return contado, perpetuo, cobros


def _simular_todo(series: dict, datos: dict) -> dict[str, Resultado]:
    costes = Costes(datos["comision_contado"], datos["comision_futuros"], datos["deslizamiento"])
    return {s: simular(*v, costes, datos["desbalance"]) for s, v in series.items()}


def ejecutar(raiz: Path, config: dict) -> str:
    datos = config["financiacion"]
    exigir_descubrimiento(datos)
    desde, hasta = _limites(datos["desde"], datos["hasta"])
    series = {s: _series(raiz, s, desde, hasta, "financiacion") for s in datos["mercados"]}
    texto = informe(_simular_todo(series, datos), datos)
    salida = raiz / "datos" / "resultados" / "financiacion.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    return texto


def faltan_datos(series: dict, desde: int, hasta: int) -> list[str]:
    """Series con huecos de más de un día entre `desde` y `hasta`; solo mira sus fechas."""
    faltan = []
    for simbolo, partes in series.items():
        for nombre, lista in zip(datos_binance.TIPOS, partes, strict=True):
            puntos = [desde, *(x.epoch for x in lista), hasta]
            if any(b - a > HUECO_MAXIMO for a, b in pairwise(puntos)):
                faltan.append(f"{simbolo} {nombre}")
    return faltan


def confirmar(
    raiz: Path, config: dict, abrir: bool = False, descargar: Callable = datos_binance.descargar
) -> str:
    """Aplica el criterio de confirmación. Sin `abrir`, lo ensaya con el descubrimiento."""
    datos = config["financiacion"]
    resultados = raiz / "datos" / "resultados"
    marca = resultados / MARCA
    if not abrir:
        exigir_descubrimiento(datos)
        meses, prefijo = (datos["desde"], datos["hasta"]), "financiacion"
    else:
        if marca.exists():
            raise SystemExit(f"La confirmación ya se miró y no se repite. Resultado guardado en {marca}.")
        meses, prefijo = CONFIRMACION, PREFIJO_CONFIRMACION
        fallos = descargar(raiz, datos["mercados"], *meses, prefijo=prefijo)
        if fallos:
            raise SystemExit("No se abre la confirmación; falló la descarga de:\n  " + "\n  ".join(fallos))
    desde, hasta = _limites(*meses)
    series = {s: _series(raiz, s, desde, hasta, prefijo) for s in datos["mercados"]}
    if abrir and (faltan := faltan_datos(series, desde, hasta)):
        raise SystemExit(f"No se abre la confirmación: faltan datos en {', '.join(faltan)}.")
    simulados = _simular_todo(series, datos)
    if abrir:
        aprueba = all(f[3] for f in veredicto(medidas(combinar([r.curva for r in simulados.values()])), datos))
        frase = (
            "**CONFIRMADA.** Siguiente paso: testnet y papel, no dinero real."
            if aprueba else "**NO confirmada.** Se cierra la etapa 10."
        )
        titulo = "Confirmación de E10.1"
    else:
        frase = "**Ensayo: no decide nada. La confirmación no se ha tocado.**"
        titulo = "Ensayo de la confirmación de E10.1 (datos ya usados)"
    texto = informe(simulados, datos, titulo, meses, frase)
    resultados.mkdir(parents=True, exist_ok=True)
    if abrir:  # La marca se escribe antes de enseñar nada.
        with marca.open("x", encoding="utf-8") as salida:
            json.dump({"mirada": datetime.now(UTC).isoformat(), "informe": texto}, salida, ensure_ascii=False, indent=2)
    nombre = "financiacion_confirmacion.md" if abrir else "financiacion_ensayo.md"
    (resultados / nombre).write_text(texto, encoding="utf-8")
    return texto
