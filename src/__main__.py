"""Punto de entrada: python -m src <orden>."""

import argparse
import asyncio
import time
from pathlib import Path

import websockets
import yaml

from src import velas
from src.api import deriv

RAIZ = Path(__file__).resolve().parent.parent
DIA = 86400


ERRORES = (deriv.ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException)


async def descargar_archivo(pedir: deriv.Pedir, simbolo: str, granularidad: int, dias: int) -> None:
    ahora = int(time.time())
    desde = ahora - dias * DIA
    archivo = velas.ruta_historico(RAIZ, simbolo, granularidad)
    guardadas = velas.cargar(archivo) if archivo.exists() else []
    inicio = velas.rango_pendiente(guardadas, granularidad, desde)
    nuevas = await deriv.descargar_velas(pedir, simbolo, granularidad, inicio, ahora)
    todas = velas.unir(guardadas, nuevas, desde)
    velas.guardar(archivo, todas)
    print(
        f"{simbolo:<10} {granularidad:>5}s  {len(todas):>6} velas "
        f"({len(nuevas)} nuevas)  {archivo.name}"
    )


async def descargar(config: dict) -> list[str]:
    """Descarga el histórico y devuelve los fallos, sin que uno detenga a los demás."""
    periodos = ((60, config["historico"]["dias_1m"]), (DIA, config["historico"]["dias_1d"]))
    fallos: list[str] = []

    async def trabajo(pedir: deriv.Pedir) -> None:
        for simbolo in config["indices"]:
            for granularidad, dias in periodos:
                try:
                    await descargar_archivo(pedir, simbolo, granularidad, dias)
                except ERRORES as error:
                    fallos.append(f"{simbolo} {granularidad}s: {error}")
                    print(f"{simbolo:<10} {granularidad:>5}s  FALLÓ", flush=True)

    await deriv.con_conexion(trabajo)
    return fallos


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m src", description=__doc__)
    parser.add_argument("orden", choices=["descargar"], help="descargar: baja el histórico de velas")
    parser.parse_args()
    config = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    fallos = asyncio.run(descargar(config))
    if fallos:
        raise SystemExit(
            "No se pudo completar la descarga de:\n  " + "\n  ".join(fallos)
            + "\nLo ya guardado se conserva. Vuelve a ejecutar la orden más tarde."
        )


if __name__ == "__main__":
    main()
