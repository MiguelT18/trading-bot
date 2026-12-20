"""Cuenta de papel de IBKR por IB Gateway o TWS en este equipo, con ib_async."""

from nexa.operar.ordenes import Abierta, Ejecucion, ErrorCuenta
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
        getattr(self.ib, "sleep", lambda _: None)(1)  # ib_async solo actualiza mientras atiende sus mensajes.
        return {p.contract.localSymbol or p.contract.symbol: float(p.position) for p in self.ib.positions() if p.position}

    def precio(self, simbolo: str) -> float:
        for posicion in self.ib.portfolio():
            if (posicion.contract.localSymbol or posicion.contract.symbol) == simbolo:
                return float(posicion.marketPrice)
        raise ErrorCuenta(f"IBKR: sin precio de {simbolo}.")

    def redondear(self, simbolo: str, cantidad: float, precio: float | None = None) -> float:
        return float(int(cantidad + 1e-9))  # Unidades enteras (supuesto, hasta tener los contratos).

    def _contrato(self, simbolo: str):
        for posicion in self.ib.positions():
            contrato = posicion.contract
            if (contrato.localSymbol or contrato.symbol) == simbolo:
                contrato.exchange = contrato.exchange or "SMART"
                return contrato
        raise ErrorCuenta(f"IBKR: todavía no hay contrato definido para {simbolo}.")

    def _colocar(self, contrato, orden):
        return self.ib.placeOrder(contrato, orden)

    def enviar(self, simbolo: str, lado: str, cantidad: float, id_cliente: str, reducir: bool = False) -> Ejecucion:
        from ib_async import MarketOrder

        operacion = self._colocar(self._contrato(simbolo), MarketOrder(lado, cantidad, orderRef=id_cliente, tif="DAY"))
        for _ in range(30):
            if operacion.isDone():
                break
            self.ib.sleep(1)
        comisiones: dict[str, float] = {}
        for parte in operacion.fills:
            informe = parte.commissionReport
            if informe and informe.currency:
                comisiones[informe.currency] = comisiones.get(informe.currency, 0.0) + informe.commission
        estado = operacion.orderStatus
        return Ejecucion(str(operacion.order.orderId), float(estado.filled), float(estado.avgFillPrice), comisiones)

    def stop(self, simbolo: str, lado: str, cantidad: float, precio: float, id_cliente: str) -> str:
        from ib_async import StopOrder

        orden = StopOrder(lado, cantidad, precio, orderRef=id_cliente, tif="GTC")
        return str(self._colocar(self._contrato(simbolo), orden).order.orderId)

    def abiertas(self) -> list[Abierta]:
        self.ib.reqAllOpenOrders()
        return [Abierta(str(t.order.orderId), t.contract.localSymbol or t.contract.symbol, t.order.action,
                        float(t.order.totalQuantity), t.order.orderType.startswith("STP"))
                for t in self.ib.openTrades()]

    def cancelar(self, orden: Abierta) -> None:
        for operacion in self.ib.openTrades():
            if str(operacion.order.orderId) == orden.id:
                self.ib.cancelOrder(operacion.order)

    def cancelar_todo(self) -> None:
        self.ib.reqGlobalCancel()
