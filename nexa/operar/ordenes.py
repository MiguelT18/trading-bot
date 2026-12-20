"""Lo común a las órdenes de cualquier cuenta de práctica."""

from typing import NamedTuple


class ErrorCuenta(Exception):
    """La cuenta rechazó o no respondió una petición. El texto no lleva claves ni firmas."""


class Ejecucion(NamedTuple):
    id: str
    cantidad: float  # Lo ejecutado.
    precio: float  # Medio obtenido.
    comisiones: dict  # Moneda -> importe.


class Abierta(NamedTuple):
    id: str
    simbolo: str
    lado: str  # BUY o SELL
    cantidad: float
    es_stop: bool
