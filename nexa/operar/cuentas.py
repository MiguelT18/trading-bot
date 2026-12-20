"""Abre las cuentas de práctica configuradas, después de comprobar que ninguna es real."""

from pathlib import Path

from nexa.operar.binance import Contado, Futuros
from nexa.operar.ibkr import Papel
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo, exigir_binance, exigir_ibkr, leer_env

CLAVES = {
    "contado": ("BINANCE_TESTNET_SPOT_KEY", "BINANCE_TESTNET_SPOT_SECRET"),
    "futuros": ("BINANCE_TESTNET_FUTURES_KEY", "BINANCE_TESTNET_FUTURES_SECRET"),
}


def abrir(raiz: Path, config: dict, con_ibkr: bool = True, fallos: list | None = None) -> dict:
    """Las cuentas que tienen claves (Binance) o están activadas (IBKR). Se comprueba todo antes de conectar.

    Con `fallos`, una cuenta que no responde se anota ahí y se sigue con las demás (para el botón de parada).
    Tampoco un bloqueo de IBKR impide entonces cerrar Binance: esa cuenta no se abre y se anota.
    """
    ajustes = config["automatico"]
    urls = {"contado": exigir_binance("contado", ajustes["binance_contado"]),
            "futuros": exigir_binance("futuros", ajustes["binance_futuros"])}
    ibkr = ajustes["ibkr"]
    if fallos is None:
        exigir_ibkr(ibkr["equipo"], ibkr["puerto"])

    cuentas = {}
    valores = leer_env(raiz / ".env", tuple(c for par in CLAVES.values() for c in par))
    for nombre, clase in (("contado", Contado), ("futuros", Futuros)):
        clave, secreto = (valores.get(c) for c in CLAVES[nombre])
        if clave and secreto:
            cuentas[nombre] = clase(urls[nombre], clave, secreto, ajustes["mercados_binance"])
    if con_ibkr and ibkr["activo"]:
        try:
            cuentas["ibkr"] = Papel(ibkr["equipo"], ibkr["puerto"], ibkr["cliente"])
        except (ErrorCuenta, Bloqueo) as error:  # Papel comprueba el puerto y que la sesión sea de papel.
            if fallos is None:
                raise
            fallos.append(f"ibkr: {error}")
    if not cuentas:
        raise Bloqueo("No hay ninguna cuenta de práctica: faltan las claves de la testnet en .env "
                      f"({', '.join(c for par in CLAVES.values() for c in par)}) o activar automatico.ibkr.")
    return cuentas
