"""Filtros de descarte de Miguel (E1.6): cada uno se puede activar o no."""

from collections.abc import Callable

from zentora.analisis.senales import Senal


def fuerza_debil(senal: Senal, parametros: dict) -> bool:
    """La tendencia de 1H a favor es poco fuerte: sugiere un cambio de tendencia."""
    return senal.fuerza_1h < parametros["fuerza_minima"]


def lateral(senal: Senal, parametros: dict) -> bool:
    """El 15m va y viene entre un piso y un techo: eficiencia muy baja."""
    return senal.eficiencia_15m < parametros["eficiencia_lateral"]


def pullback_perfecto(senal: Senal, parametros: dict) -> bool:
    """Retroceso casi en línea recta: sospecha de manipulación (solo pullback)."""
    perfecta = parametros["eficiencia_perfecta"]
    return senal.eficiencia_retroceso is not None and senal.eficiencia_retroceso >= perfecta


def cuatro_horas_en_contra(senal: Senal, parametros: dict) -> bool:
    """La temporalidad mayor (4H) va en contra de la operación."""
    return senal.tendencia_4h == "en_contra"


FILTROS: dict[str, Callable[[Senal, dict], bool]] = {
    "fuerza_debil": fuerza_debil,
    "lateral": lateral,
    "pullback_perfecto": pullback_perfecto,
    "4h_en_contra": cuatro_horas_en_contra,
}


def aplicar(senales: list[Senal], activos: list[str] | tuple[str, ...], parametros: dict) -> list[Senal]:
    """Quita las señales que descarta alguno de los filtros activos."""
    desconocidos = set(activos) - set(FILTROS)
    if desconocidos:
        raise ValueError(f"Filtros desconocidos: {', '.join(sorted(desconocidos))}.")
    return [s for s in senales if not any(FILTROS[f](s, parametros) for f in activos)]
