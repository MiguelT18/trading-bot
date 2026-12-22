"""Bloqueo de cuentas reales: Nexa se niega a arrancar ante una dirección o una cuenta que no sea de práctica."""

import os
from pathlib import Path

# Las únicas direcciones admitidas. No hay opción para saltarse esta lista: pasar a real exige otro DEC.
# testnet.binancefuture.com ya no está: redirige a Binance Demo.
DIRECCIONES = {
    "contado": ("https://demo-api.binance.com", "https://testnet.binance.vision"),
    "futuros": ("https://demo-fapi.binance.com",),
}
PUERTOS_PAPEL = (4002, 7497)  # IB Gateway y TWS en papel; 4001 y 7496 son los reales.
SALIDA_BLOQUEO = 3  # Código de salida que el vigilante no reintenta.


class Bloqueo(Exception):
    """Algo no es de práctica o falta configuración: no se arranca."""


def exigir_binance(tipo: str, url: str) -> str:
    """Devuelve la dirección base. En contado se admite con el «/api» final que da la documentación."""
    if tipo == "contado":
        url = url.removesuffix("/api")
    if url not in DIRECCIONES[tipo]:
        raise Bloqueo(f"Binance {tipo}: «{url}» no es una dirección de prueba. Nexa solo opera en cuentas de práctica.")
    return url


def exigir_ibkr(equipo: str, puerto: int) -> None:
    if equipo != "127.0.0.1" or puerto not in PUERTOS_PAPEL:
        raise Bloqueo(f"IBKR {equipo}:{puerto} no es la sesión de papel de este equipo (puertos {PUERTOS_PAPEL}).")


def exigir_cuentas_papel(cuentas: list[str]) -> None:
    """Las cuentas de papel empiezan por D (DU o DF); las reales, por U u otra letra."""
    if not cuentas or not all(c.upper().startswith("D") for c in cuentas):
        raise Bloqueo("IBKR: la sesión abierta no es (solo) de papel. Entra en IB Gateway con el usuario de papel.")


def leer_env(archivo: Path, claves: tuple[str, ...], entorno: bool = True) -> dict[str, str]:
    """Las variables pedidas, del .env y, salvo con `entorno=False`, del entorno (que manda). Nunca se muestran."""
    valores = {}
    if archivo.is_file():
        for linea in archivo.read_text(encoding="utf-8-sig").splitlines():
            clave, separador, valor = linea.strip().partition("=")
            if separador and clave.strip() in claves:
                valores[clave.strip()] = valor.strip().strip('"').strip("'")
    valores.update({c: os.environ[c] for c in claves if entorno and os.environ.get(c)})
    return {c: v for c, v in valores.items() if v}
