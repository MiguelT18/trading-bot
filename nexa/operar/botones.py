"""Botones de parada y reanudación: marcan el almacén y la copia local, y cierran las cuentas de práctica."""

from pathlib import Path

from nexa.operar import almacen, cuentas, parada
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo


def parar(raiz: Path, config: dict) -> str | None:
    """Devuelve None si todo quedó cerrado, o lo que hay que revisar a mano."""
    parada.activar(raiz)  # Primero las marcas: desde ya no se abre nada.
    fallos: list[str] = []
    try:
        almacen.abrir(raiz, config).parar()
    except (ErrorCuenta, Bloqueo) as error:
        fallos.append(f"No se pudo marcar la parada en el almacén; un Nexa en otro equipo puede volver a abrir ({error})")
    try:
        fallos += parada.cerrar_todo(cuentas.abrir(raiz, config, fallos=fallos))
    except Bloqueo as error:
        fallos.append(str(error))
    if fallos:
        return "Revisa a mano:\n  " + "\n  ".join(fallos)
    print("Nexa parada: órdenes canceladas y posiciones cerradas. Para volver: python -m nexa reanudar")
    return None


def reanudar(raiz: Path, config: dict) -> str | None:
    try:
        almacen.abrir(raiz, config).reanudar()
    except (ErrorCuenta, Bloqueo) as error:
        return f"No se pudo quitar la marca del almacén, así que Nexa sigue parada ({error})"
    parada.reanudar(raiz)
    print("Marca de parada quitada.")
    return None
