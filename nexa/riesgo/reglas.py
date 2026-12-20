"""Límites de riesgo de docs/03: cuánto arriesgar y si una señal se puede operar."""

import math

DIA = 86400
HOLGURA = 1e-9  # USD: una pérdida justo en el límite no lo supera por el redondeo binario.
RIESGO_MINIMO_PCT = 0.5  # Por operación, en % del saldo actual (DEC-060).


def riesgo_usd(reglas: dict, saldo: float, pct: float | None = None) -> float:
    """USD que se arriesgan en una operación: `pct` % del saldo actual (DEC-060 y DEC-061)."""
    pct = reglas["riesgo_por_operacion_pct"] if pct is None else pct
    maximo = reglas["perdida_maxima_pct"]
    if not RIESGO_MINIMO_PCT <= pct <= maximo:
        raise ValueError(f"El riesgo por operación va de {RIESGO_MINIMO_PCT} a {maximo:g} % del saldo.")
    return saldo * pct / 100


def lote_maximo(perdida_por_lote: float, limite: float, paso: float, minimo: float, maximo: float) -> float | None:
    """Mayor múltiplo de `paso` cuya pérdida no pasa de `limite`; None si ni el mínimo cabe."""
    pasos = math.floor(min(limite / perdida_por_lote, maximo) / paso + 1e-9)
    lote = round(pasos * paso, 8)
    return lote if pasos >= 1 and lote >= minimo else None


def motivo_distancias(distancia_stop: float, distancia_objetivo: float, minima: float) -> str | None:
    """MT5 exige una distancia mínima de precio entre el precio y el stop o el objetivo."""
    if distancia_stop < minima:
        return "stop_demasiado_cerca"
    if distancia_objetivo < minima:
        return "objetivo_demasiado_cerca"
    return None


class Limites:
    """Estado de los límites. Las señales deben llegar en orden de tiempo.

    `saldo` es el saldo actual: crece y baja con cada operación anotada.
    """

    def __init__(self, reglas: dict, saldo: float):
        self.reglas = reglas
        self.saldo = saldo
        self._libre_desde = 0  # Hasta entonces hay una operación abierta.
        self._pausa_hasta = 0
        self._racha = 0
        self._abiertas_por_dia: dict[int, int] = {}
        self._resultado_por_dia: dict[int, float] = {}

    def motivo_rechazo(self, momento: int, cabe: bool = True) -> str | None:
        """`cabe`: si el lote mínimo respeta el riesgo por operación."""
        dia = momento // DIA
        if momento < self._libre_desde:
            return "operacion_abierta"
        if not cabe:
            return "stop_demasiado_lejos"
        if momento < self._pausa_hasta:
            return "pausa_por_racha"
        limite = self.saldo * self.reglas["perdida_diaria_pct"] / 100
        if self._resultado_por_dia.get(dia, 0.0) <= -limite + HOLGURA:
            return "perdida_diaria"
        if self._abiertas_por_dia.get(dia, 0) >= self.reglas["operaciones_dia"]:
            return "operaciones_dia"
        return None

    def registrar(self, apertura: int, cierre: int, resultado: float) -> None:
        """Anota una operación. Como solo hay una a la vez, se registra al abrirla."""
        self._libre_desde = cierre
        self.saldo += resultado
        dia = apertura // DIA
        self._abiertas_por_dia[dia] = self._abiertas_por_dia.get(dia, 0) + 1
        dia_cierre = cierre // DIA
        self._resultado_por_dia[dia_cierre] = (
            self._resultado_por_dia.get(dia_cierre, 0.0) + resultado
        )
        self._racha = self._racha + 1 if resultado < 0 else 0
        if self._racha >= self.reglas["racha"]:
            self._pausa_hasta = cierre + self.reglas["pausa_min"] * 60
            self._racha = 0
