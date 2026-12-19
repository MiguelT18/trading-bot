"""Tramos de fechas del backtest: entrenamiento, validación y reserva final (DEC-026)."""

import json
from datetime import UTC, date, datetime
from pathlib import Path

TRAMOS = ("entrenamiento", "validacion", "reserva")


def a_epoch(valor: date | datetime | str) -> int:
    """Segundos UTC de una fecha del `config.yaml` (a las 00:00 si no trae hora)."""
    if isinstance(valor, str):
        valor = datetime.fromisoformat(valor)
    if not isinstance(valor, datetime):
        valor = datetime(valor.year, valor.month, valor.day)
    return int(valor.replace(tzinfo=UTC).timestamp())


def limites(config: dict, seccion: str = "backtest") -> dict[str, tuple[int, int]]:
    """Inicio y fin (excluido) de cada tramo de `config[seccion]`. Seguidos, sin solaparse y en orden."""
    fechas = config[seccion]["tramos"]
    if set(fechas) != set(TRAMOS):
        raise ValueError(f"Los tramos de config.yaml deben ser {', '.join(TRAMOS)}.")
    resultado = {t: (a_epoch(fechas[t][0]), a_epoch(fechas[t][1])) for t in TRAMOS}
    anterior = None
    for tramo in TRAMOS:
        desde, hasta = resultado[tramo]
        if desde >= hasta or (anterior is not None and desde != anterior):
            raise ValueError(f"El tramo {tramo} no sigue al anterior o está vacío.")
        anterior = hasta
    return resultado


def contiene(limite: tuple[int, int], momento: int) -> bool:
    return limite[0] <= momento < limite[1]


def gastar_reserva(raiz: Path, ahora: datetime | None = None) -> None:
    """Anota que se miró la reserva final; una segunda vez se rechaza."""
    registro = raiz / "datos" / "resultados" / "reserva_usada.json"
    if registro.exists():
        usada = json.loads(registro.read_text(encoding="utf-8"))["fecha"]
        raise SystemExit(
            f"La reserva final ya se usó el {usada}: mirarla otra vez la invalida "
            "(DEC-026). Hace falta historial nuevo."
        )
    registro.parent.mkdir(parents=True, exist_ok=True)
    fecha = (ahora or datetime.now(UTC)).isoformat(timespec="seconds")
    registro.write_text(json.dumps({"fecha": fecha}), encoding="utf-8")
