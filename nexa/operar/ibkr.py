"""Cuenta de papel de IBKR por IB Gateway o TWS en este equipo, con ib_async."""

from nexa.operar.binance import ErrorCuenta
from nexa.operar.seguridad import exigir_cuentas_papel, exigir_ibkr


class Papel:
    nombre = "ibkr"

    def __init__(self, equipo: str, puerto: int, cliente: int, ib=None):
        exigir_ibkr(equipo, puerto)
        if ib is None:
            from ib_async import IB  # Solo hace falta si de verdad se usa IBKR.

            ib = IB()
        self.ib = ib
        try:
            ib.connect(equipo, puerto, clientId=cliente, timeout=10)
        except (OSError, TimeoutError) as error:
            raise ErrorCuenta(f"IB Gateway no responde en el puerto {puerto} ({type(error).__name__}).") from None
        try:
            exigir_cuentas_papel(ib.managedAccounts())
        except Exception:
            ib.disconnect()
            raise

    def saldo(self) -> float:
        for valor in self.ib.accountSummary():
            if valor.tag == "NetLiquidation":
                return float(valor.value)
        raise ErrorCuenta("IBKR no devolvió el saldo de la cuenta.")

    def posiciones(self) -> dict[str, float]:
        return {p.contract.localSymbol or p.contract.symbol: float(p.position) for p in self.ib.positions() if p.position}
