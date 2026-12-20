"""Botón de parada: deja una marca, cancela las órdenes y cierra las posiciones de las cuentas de práctica."""

import time
from pathlib import Path

from nexa.operar.ordenes import ErrorCuenta

PASADAS = 20  # Una venta grande puede no caber en una sola orden.


def marca(raiz: Path) -> Path:
    return raiz / "datos" / "operar" / "PARAR"


def activa(raiz: Path) -> bool:
    return marca(raiz).exists()


def activar(raiz: Path) -> None:
    marca(raiz).parent.mkdir(parents=True, exist_ok=True)
    marca(raiz).write_text(time.strftime("%Y-%m-%d %H:%M:%S"), encoding="utf-8")


def reanudar(raiz: Path) -> None:
    marca(raiz).unlink(missing_ok=True)


def cerrar_todo(cuentas: dict) -> list[str]:
    """Devuelve lo que no se pudo cancelar o cerrar; un fallo no detiene lo demás."""
    fallos: list[str] = []
    for nombre, cuenta in cuentas.items():
        try:
            cuenta.cancelar_todo()
        except ErrorCuenta as error:
            fallos.append(f"{nombre}: no se pudieron cancelar las órdenes ({error})")
        fallidos: set[str] = set()
        for pasada in range(PASADAS):
            try:
                pendientes = {s: q for s, q in cuenta.posiciones().items()
                              if s not in fallidos and cuenta.redondear(s, abs(q))}
            except ErrorCuenta as error:
                fallos.append(f"{nombre}: no se pudieron leer las posiciones ({error})")
                break
            if not pendientes:
                break
            for numero, (simbolo, cantidad) in enumerate(pendientes.items()):
                try:
                    cuenta.enviar(simbolo, "SELL" if cantidad > 0 else "BUY", cuenta.redondear(simbolo, abs(cantidad)),
                                  f"nx-parar-{int(time.time())}-{pasada}-{numero}", reducir=True)
                except ErrorCuenta as error:
                    fallidos.add(simbolo)
                    fallos.append(f"{nombre} {simbolo}: no se pudo cerrar ({error})")
        else:
            fallos.append(f"{nombre}: tras {PASADAS} pasadas aún quedan posiciones")
    return fallos
