"""Botón de parada: deja una marca, cancela las órdenes y cierra las posiciones de las cuentas de práctica."""

import time
from pathlib import Path

from nexa.operar.ordenes import ErrorCuenta

PASADAS = 20  # Una venta grande puede no caber en una sola orden.
ESPERA = 5  # Segundos antes de volver a mirar.


def marca(raiz: Path) -> Path:
    return raiz / "datos" / "operar" / "PARAR"


def activa(raiz: Path) -> bool:
    return marca(raiz).exists()


def activar(raiz: Path) -> None:
    marca(raiz).parent.mkdir(parents=True, exist_ok=True)
    marca(raiz).write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")


def reanudar(raiz: Path) -> None:
    marca(raiz).unlink(missing_ok=True)


def cerrar_todo(cuentas: dict, dormir=time.sleep, hechas: list | None = None) -> list[str]:
    """Devuelve lo que no se pudo cancelar o cerrar. Ningún fallo detiene lo demás.

    Una segunda vuelta, unos segundos después, recoge lo que el bucle estuviera enviando. En IBKR solo se avisa:
    allí una venta de más abriría un corto. En `hechas` quedan las órdenes ejecutadas, para anotarlas después. No se
    pide ningún precio antes de cerrar: el de referencia se lee al final.
    """
    hechas = [] if hechas is None else hechas
    fallos: list[str] = []
    fallidos: set = set()
    for nombre, cuenta in cuentas.items():
        try:
            cuenta.cancelar_todo()
        except Exception as error:  # noqa: BLE001  # El botón de parada sigue pase lo que pase.
            fallos.append(f"{nombre}: no se pudieron cancelar las órdenes ({_texto(error)})")
        _cerrar(nombre, cuenta, fallidos, fallos, hechas)
    dormir(ESPERA)
    for nombre, cuenta in cuentas.items():
        if nombre != "ibkr":
            _cerrar(nombre, cuenta, fallidos, fallos, hechas)
        try:
            quedan = [s for s, q in _abiertas_por_cerrar(nombre, cuenta).items()
                      if (nombre, s) not in fallidos and not _es_resto(nombre, cuenta, s, abs(q))]
        except Exception as error:  # noqa: BLE001
            quedan = []
            fallos.append(f"{nombre}: no se pudo comprobar que no queda nada ({_texto(error)})")
        if quedan:
            fallos.append(f"{nombre}: todavía aparecen posiciones en {', '.join(quedan)}")
    for orden in hechas:  # Ya está todo cerrado: ahora sí, para medir el deslizamiento.
        orden["precio_referencia"] = _precio(cuentas[orden["cuenta"]], orden["simbolo"])
    return fallos


def _texto(error: Exception) -> str:
    return str(error) if isinstance(error, ErrorCuenta) else type(error).__name__


def _es_resto(nombre: str, cuenta, simbolo: str, cantidad: float) -> bool:
    """En contado, lo que no llega al mínimo en USDT no se puede vender; en futuros, reducir sí se puede."""
    precio = _precio(cuenta, simbolo) if nombre == "contado" else None
    return precio is not None and not cuenta.redondear(simbolo, cantidad, precio)


def _abiertas_por_cerrar(nombre: str, cuenta) -> dict[str, float]:
    return {s: q for s, q in cuenta.posiciones().items() if q and cuenta.redondear(s, abs(q))}


def _precio(cuenta, simbolo: str) -> float | None:
    try:
        return cuenta.precio(simbolo)
    except Exception:  # noqa: BLE001  Solo sirve para medir el deslizamiento: nunca impide cerrar.
        return None


def _cerrar(nombre: str, cuenta, fallidos: set, fallos: list[str], hechas: list) -> None:
    """Cierra una vez lo que se lee ahora. Nunca envía más de lo leído ni repite una orden sin ejecutar."""
    try:
        posiciones = _abiertas_por_cerrar(nombre, cuenta)
    except Exception as error:  # noqa: BLE001
        fallos.append(f"{nombre}: no se pudieron leer las posiciones ({_texto(error)})")
        return
    try:
        en_cola = {o.simbolo for o in cuenta.abiertas() if not o.es_stop}
    except Exception:  # noqa: BLE001
        en_cola = set()  # Ya se avisó al cancelar; en Binance cerrar de todos modos no puede abrir un corto.
    for numero, (simbolo, posicion) in enumerate(posiciones.items()):
        if (nombre, simbolo) in fallidos:
            continue
        try:
            if simbolo in en_cola:
                raise ErrorCuenta("hay una orden sin ejecutar; no se envía otra")
            restante = abs(posicion)
            for trozo in range(PASADAS):
                cantidad = cuenta.redondear(simbolo, restante)
                if not cantidad:
                    break
                lado = "SELL" if posicion > 0 else "BUY"
                try:
                    hecho = cuenta.enviar(simbolo, lado, cantidad, f"nx-parar-{int(time.time())}-{numero}-{trozo}",
                                          reducir=True)
                except ErrorCuenta:
                    if _es_resto(nombre, cuenta, simbolo, cantidad):
                        break  # Rechazado por pequeño: no hay nada que cerrar.
                    raise
                if hecho.cantidad:
                    hechas.append({"momento": time.time(), "cuenta": nombre, "simbolo": simbolo, "lado": lado,
                                   "cantidad_pedida": cantidad, "hecho": hecho})
                if hecho.cantidad < cantidad * 0.999:
                    raise ErrorCuenta(f"se ejecutaron {hecho.cantidad} de {cantidad}; la orden puede seguir en cola")
                restante -= hecho.cantidad
            else:
                raise ErrorCuenta(f"tras {PASADAS} órdenes aún queda posición")
        except Exception as error:  # noqa: BLE001
            fallidos.add((nombre, simbolo))
            fallos.append(f"{nombre} {simbolo}: no se pudo cerrar ({_texto(error)})")
