"""Cupo gratuito de cada proveedor del chat: por minuto, por día y pausa tras un 429 (E7.4-e, DEC-067)."""

import json
import os
import threading
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

VENTANA = "24h"  # `reinicio` para quien no dice a qué hora reinicia: se cuentan las últimas 24 horas.
_DOS_DIAS = 172_800


class Cupo:
    """Cuenta las peticiones de cada proveedor (también las fallidas) y lo guarda: un reinicio no lo olvida."""

    def __init__(self, archivo: Path, reloj: Callable[[], float] = time.time):
        self.archivo, self._reloj = archivo, reloj
        self._cerrojo = threading.Lock()

    def _leer(self) -> dict:
        try:
            datos = json.loads(self.archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return datos if isinstance(datos, dict) else {}

    def _guardar(self, datos: dict) -> None:
        self.archivo.parent.mkdir(parents=True, exist_ok=True)
        temporal = self.archivo.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos), encoding="utf-8")
        os.replace(temporal, self.archivo)

    @staticmethod
    def _de(datos: dict, proveedor: str) -> dict:
        todos = datos.get("proveedores")
        propio = todos.get(proveedor) if isinstance(todos, dict) else None
        return propio if isinstance(propio, dict) else {}

    def _cambiar(self, datos: dict, proveedor: str, **cambios) -> None:
        todos = datos.get("proveedores")
        todos = todos if isinstance(todos, dict) else {}
        self._guardar({**datos, "proveedores": {**todos, proveedor: {**self._de(datos, proveedor), **cambios}}})

    def reservar(self, proveedor: str, por_minuto: int, por_dia: int, reinicio: str) -> str | None:
        """Gasta una petición antes de enviarla y devuelve None; si no se puede, el motivo y no gasta nada.

        `reinicio` es la zona horaria en cuya medianoche se renueva el día, o «24h».
        """
        with self._cerrojo:
            ahora = self._reloj()
            datos = self._leer()
            propio = self._de(datos, proveedor)
            pausa = propio.get("pausa")
            if isinstance(pausa, int | float) and ahora < pausa:
                return "pausa"
            envios = [t for t in propio.get("envios", []) if isinstance(t, int | float) and ahora - t < _DOS_DIAS]
            if reinicio == VENTANA:
                hoy = sum(ahora - t < 86_400 for t in envios)
            else:
                zona = ZoneInfo(reinicio)
                dia = datetime.fromtimestamp(ahora, zona).date()
                hoy = sum(datetime.fromtimestamp(t, zona).date() >= dia for t in envios)
            if hoy >= por_dia:
                return "cupo_dia"
            if sum(ahora - t < 60 for t in envios) >= por_minuto:
                return "cupo_minuto"
            self._cambiar(datos, proveedor, envios=[*envios, ahora])
            return None

    def pausar(self, proveedor: str, segundos: float) -> None:
        with self._cerrojo:
            self._cambiar(self._leer(), proveedor, pausa=self._reloj() + segundos)

    def anotar(self, proveedor: str, modelo: str) -> None:
        """Quién contestó la última vez."""
        with self._cerrojo:
            self._guardar({**self._leer(), "ultimo": {"proveedor": proveedor, "modelo": modelo}})

    def ultimo(self) -> dict | None:
        ultimo = self._leer().get("ultimo")
        return ultimo if isinstance(ultimo, dict) else None
