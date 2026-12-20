"""Botones de parada y reanudación: marcan el almacén y la copia local, y cierran las cuentas de práctica."""

from pathlib import Path

from nexa.operar import almacen, cuentas, parada, registro
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo


def parar(raiz: Path, config: dict) -> str | None:
    """Devuelve None si todo quedó cerrado, o lo que hay que revisar a mano."""
    parada.activar(raiz)  # Primero las marcas: desde ya no se abre nada.
    fallos: list[str] = []
    guardado, hechas = None, []
    try:
        guardado = almacen.abrir(raiz, config)
        guardado.parar()
        if isinstance(guardado, almacen.Archivo):
            print("Ojo: esta parada solo vale en este equipo. Si hay un Nexa en Render, pon NEXA_ALMACEN=supabase "
                  "en .env y repite.")
    except Exception as error:  # noqa: BLE001  Pase lo que pase, hay que seguir y cerrar las cuentas.
        texto = error if isinstance(error, (ErrorCuenta, Bloqueo)) else type(error).__name__
        fallos.append(f"No se pudo marcar la parada en el almacén; un Nexa en otro equipo puede volver a abrir ({texto})")
    try:
        fallos += parada.cerrar_todo(cuentas.abrir(raiz, config, fallos=fallos), hechas=hechas)
    except Bloqueo as error:
        fallos.append(str(error))
    _anotar(guardado or almacen.Archivo(raiz), hechas)  # Después de cerrar: un almacén lento no lo retrasa.
    if fallos:
        return "Revisa a mano:\n  " + "\n  ".join(fallos)
    print("Nexa parada: órdenes canceladas y posiciones cerradas. Para volver: python -m nexa reanudar")
    return None


def _anotar(guardado, hechas: list[dict]) -> None:
    for orden in hechas:
        hecho, esperado = orden.pop("hecho"), orden.pop("precio_referencia", None)
        signo = 1 if orden["lado"] == "BUY" else -1
        desliz = signo * (hecho.precio / esperado - 1) * 10_000 if hecho.precio and esperado else None
        try:
            guardado.anotar(
                "tendencia" if orden["cuenta"] == "ibkr" else "financiacion", orden.pop("momento"), "orden",
                id=hecho.id, cantidad=hecho.cantidad, precio=hecho.precio, deslizamiento_pb=desliz,
                comisiones=hecho.comisiones,
                comision_usdt=registro.en_usdt(hecho.comisiones, orden["simbolo"], hecho.precio),
                origen="parar", precio_esperado=esperado, referencia="posterior", **orden)
        except Exception as error:  # noqa: BLE001  Lo cerrado, cerrado está; se enseña lo que no se anotó.
            print(f"Sin anotar ({type(error).__name__}): {orden['cuenta']} {orden['simbolo']} {hecho.id}")


def reanudar(raiz: Path, config: dict) -> str | None:
    try:
        almacen.abrir(raiz, config).reanudar()
    except Exception as error:  # noqa: BLE001  Cualquier fallo deja a Nexa parada.
        return f"No se pudo quitar la marca del almacén, así que Nexa sigue parada ({type(error).__name__}: {error})"
    parada.reanudar(raiz)
    print("Marca de parada quitada.")
    return None
