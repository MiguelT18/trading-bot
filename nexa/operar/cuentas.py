"""Abre las cuentas de práctica configuradas, después de comprobar que ninguna es real."""

from pathlib import Path

from nexa.operar.binance import Contado, Futuros
from nexa.operar.ibkr import Papel
from nexa.operar.seguridad import Bloqueo, exigir_binance, exigir_ibkr, leer_env

CLAVES = {
    "contado": ("BINANCE_TESTNET_SPOT_KEY", "BINANCE_TESTNET_SPOT_SECRET"),
    "futuros": ("BINANCE_TESTNET_FUTURES_KEY", "BINANCE_TESTNET_FUTURES_SECRET"),
}


def abrir(raiz: Path, config: dict, con_ibkr: bool = True) -> dict:
    """Las cuentas que tienen claves (Binance) o están activadas (IBKR). Se comprueba todo antes de conectar."""
    ajustes = config["automatico"]
    urls = {"contado": exigir_binance("contado", ajustes["binance_contado"]),
            "futuros": exigir_binance("futuros", ajustes["binance_futuros"])}
    ibkr = ajustes["ibkr"]
    exigir_ibkr(ibkr["equipo"], ibkr["puerto"])

    cuentas = {}
    valores = leer_env(raiz / ".env", tuple(c for par in CLAVES.values() for c in par))
    for nombre, clase in (("contado", Contado), ("futuros", Futuros)):
        clave, secreto = (valores.get(c) for c in CLAVES[nombre])
        if clave and secreto:
            cuentas[nombre] = clase(urls[nombre], clave, secreto, ajustes["mercados_binance"])
    if con_ibkr and ibkr["activo"]:
        cuentas["ibkr"] = Papel(ibkr["equipo"], ibkr["puerto"], ibkr["cliente"])
    if not cuentas:
        raise Bloqueo("No hay ninguna cuenta de práctica: faltan las claves de la testnet en .env "
                      f"({', '.join(c for par in CLAVES.values() for c in par)}) o activar automatico.ibkr.")
    return cuentas
