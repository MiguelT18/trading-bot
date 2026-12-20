"""Abre las cuentas de práctica configuradas, después de comprobar que ninguna es real."""

from pathlib import Path

from nexa.operar.binance import Contado, Futuros
from nexa.operar.ibkr import Papel
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo, exigir_binance, exigir_ibkr, leer_env

DEMO = ("BINANCE_DEMO_API_KEY", "BINANCE_DEMO_API_SECRET")  # Una misma clave para contado y futuros.
CLAVES = {  # Según la dirección: cada entorno de prueba tiene las suyas.
    "https://demo-api.binance.com": DEMO,
    "https://demo-fapi.binance.com": DEMO,
    "https://testnet.binance.vision": ("BINANCE_TESTNET_API_KEY", "BINANCE_TESTNET_API_SECRET"),
}
IBKR = ("IBKR_HOST", "IBKR_PORT", "IBKR_CLIENT_ID")  # Si están en .env, mandan sobre config.yaml.


def abrir(raiz: Path, config: dict, con_ibkr: bool = True, fallos: list | None = None) -> dict:
    """Las cuentas que tienen claves (Binance) o están activadas (IBKR). Se comprueba todo antes de conectar.

    Con `fallos`, una cuenta que no responde se anota ahí y se sigue con las demás (para el botón de parada).
    Ningún fallo ni bloqueo de IBKR impide entonces cerrar Binance: esa cuenta no se abre y se anota.
    """
    ajustes = config["automatico"]
    urls = {"contado": exigir_binance("contado", ajustes["binance_contado"]),
            "futuros": exigir_binance("futuros", ajustes["binance_futuros"])}
    valores = leer_env(raiz / ".env", tuple(c for par in CLAVES.values() for c in par) + IBKR)
    if fallos is None:
        exigir_ibkr(*_sesion_ibkr(ajustes["ibkr"], valores)[:2])

    cuentas = {}
    for nombre, clase in (("contado", Contado), ("futuros", Futuros)):
        clave, secreto = (valores.get(c) for c in CLAVES[urls[nombre]])
        if clave and secreto:
            cuentas[nombre] = clase(urls[nombre], clave, secreto, ajustes["mercados_binance"])
    if con_ibkr and ajustes["ibkr"]["activo"]:
        try:
            cuentas["ibkr"] = Papel(*_sesion_ibkr(ajustes["ibkr"], valores))  # Comprueba puerto y sesión de papel.
        except Exception as error:  # Al parar, nada de IBKR puede impedir que se cierre Binance.
            if fallos is None:
                raise
            conocido = isinstance(error, (ErrorCuenta, Bloqueo))
            fallos.append(f"ibkr: {error if conocido else type(error).__name__}")
    if not cuentas:
        nombres = sorted({c for nombre in urls for c in CLAVES[urls[nombre]]})
        raise Bloqueo("No hay ninguna cuenta de práctica: faltan las claves en .env "
                      f"({', '.join(nombres)}) o activar automatico.ibkr.")
    return cuentas


def _sesion_ibkr(ajustes: dict, valores: dict) -> tuple[str, int, int]:
    try:
        return (valores.get("IBKR_HOST", ajustes["equipo"]), int(valores.get("IBKR_PORT", ajustes["puerto"])),
                int(valores.get("IBKR_CLIENT_ID", ajustes["cliente"])))
    except ValueError:
        raise Bloqueo("IBKR_PORT e IBKR_CLIENT_ID tienen que ser números.") from None
