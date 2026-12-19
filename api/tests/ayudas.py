"""Utilidades comunes de las pruebas con velas inventadas."""

from zentora.mercado.velas import Vela

PARAMETROS = {
    "tendencia": {"1H": {"n": 3, "umbral": 0.3}, "15m": {"n": 3, "umbral": 0.3},
                  "4H": {"n": 3, "umbral": 0.3}},
    "giro_bajas": 2,
    "tolerancia_iguales": 0.25,
    "velas_rango": 3,
    "vida_zona": 100,
    "velas_antes": 3,
    "ventana_vela_pequena": 200,
    "retroceso": 0.5,
    "plazo_pullback_min": 60,
    "margen_stop": 0.1,
    "objetivo_r": 2,
    "spike_veces": 4,
    "spike_espera": 3,
}
REGLAS = {
    "lote": 0.2,
    "perdida_maxima_stop": 0.5,
    "perdida_diaria": 5,
    "operaciones_dia": 15,
    "racha": 3,
    "pausa_min": 60,
}


def serie(*barras, paso=60):
    """Velas a partir de tuplas (open, high, low, close)."""
    return [Vela(i * paso, *barra) for i, barra in enumerate(barras)]


def plana(precio):
    return (precio, precio + 1, precio - 1, precio)
