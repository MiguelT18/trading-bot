"""Cobrar la financiación (E10.1): contado comprado y perpetuo vendido por la misma cantidad."""

import math
import statistics
from datetime import UTC, datetime
from pathlib import Path
from typing import NamedTuple

from nexa.laboratorio.costes_binance import TablaFunding
from nexa.mercado import binance, velas
from nexa.mercado import binance_financiacion as datos_binance
from nexa.mercado.binance import Funding
from nexa.mercado.velas import Vela

VELA = 8 * 3600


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


def informe(resultados: dict[str, Resultado], config: dict) -> str:
    cartera = medidas(combinar([r.curva for r in resultados.values()]))
    filas = veredicto(cartera, config)
    aprueba = all(f[3] for f in filas)
    lineas = [
        "# E10.1 · Financiación de futuros de cripto (descubrimiento)",
        "",
        f"Del {config['desde']} al {config['hasta']}. Variantes: 1. **{'APRUEBA' if aprueba else 'NO APRUEBA'}.**",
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


def ejecutar(raiz: Path, config: dict) -> str:
    datos = config["financiacion"]
    inicio = datos_binance.periodo(datos["desde"], datos["desde"])[0]
    anio, mes = datos_binance.periodo(datos["hasta"], datos["hasta"])[0]
    desde = int(datetime(*inicio, 1, tzinfo=UTC).timestamp())
    hasta = int(datetime(anio + mes // 12, mes % 12 + 1, 1, tzinfo=UTC).timestamp())
    costes = Costes(datos["comision_contado"], datos["comision_futuros"], datos["deslizamiento"])
    resultados = {}
    for simbolo in datos["mercados"]:
        archivos = {t: datos_binance.ruta(raiz, simbolo, t) for t in datos_binance.TIPOS}
        if not all(a.exists() for a in archivos.values()):
            raise SystemExit("Faltan datos: ejecuta `python -m nexa descargar-financiacion`.")
        series = [
            [v for v in velas.cargar(archivos[t]) if desde <= v.epoch < hasta] for t in ("contado", "perpetuo")
        ]
        # Nada de la confirmación entra, aunque el archivo lo tuviera.
        cobros = [c for c in binance.cargar_funding(archivos["cobros"]) if desde <= c.epoch < hasta]
        resultados[simbolo] = simular(*series, cobros, costes, datos["desbalance"])
    texto = informe(resultados, datos)
    salida = raiz / "datos" / "resultados" / "financiacion.md"
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(texto, encoding="utf-8")
    return texto
