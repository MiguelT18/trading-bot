"""Arranque en un servidor (Render): el vigilante en segundo plano y un /salud por HTTP. Solo Binance Demo.

`python -m nexa.nube` sirve; `operar` es el bucle que lanza el vigilante; `comprobar` prueba el almacén. No importa
el laboratorio ni la app, para que quepa en un servidor pequeño.
"""

import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

from nexa.operar import almacen, proceso

RAIZ = Path(__file__).resolve().parents[1]
ARRANQUE = 600  # Segundos que puede tardar en dar el primer ciclo.


def configuracion(raiz: Path) -> dict:
    config = yaml.safe_load((raiz / "config.yaml").read_text(encoding="utf-8"))
    config["automatico"]["ibkr"]["activo"] = False  # IBKR queda fuera de este despliegue (DEC-063).
    return config


def salud(raiz: Path, ahora: float, arranque: float, intervalo: int, detenido: bool = False) -> tuple[int, dict]:
    """Estado y hora del último ciclo, sin saldos: la dirección es pública."""
    margen = max(3 * intervalo, 900)
    try:
        archivo = proceso.latido(raiz)
        datos = json.loads(archivo.read_text(encoding="utf-8"))
        edad = ahora - archivo.stat().st_mtime
        estado, ciclo = datos["estado"], datos["ciclo"]
    except (OSError, ValueError, KeyError):
        estado, ciclo, edad = "arrancando", None, 0.0
    mal = (
        detenido
        or edad > margen
        or (estado == "arrancando" and ahora - arranque > ARRANQUE)
        or (estado == "error" and ahora - (ciclo or arranque) > margen)
    )
    if detenido:
        estado = "detenido"
    elif edad > margen:
        estado = "colgado"
    hora = datetime.fromtimestamp(ciclo, UTC).isoformat(timespec="seconds") if ciclo else None
    return (503 if mal else 200), {"estado": estado, "ultimo_ciclo": hora}


def servidor(raiz: Path, puerto: int, intervalo: int, detenido, equipo: str = "0.0.0.0") -> ThreadingHTTPServer:
    arranque = time.time()

    class Salud(BaseHTTPRequestHandler):
        def do_GET(self, cuerpo: bool = True):  # Nombre que exige http.server.
            if self.path != "/salud":
                self.send_error(404)
                return
            codigo, datos = salud(raiz, time.time(), arranque, intervalo, detenido())
            texto = json.dumps(datos).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(texto)))
            self.end_headers()
            if cuerpo:
                self.wfile.write(texto)

        def do_HEAD(self):
            self.do_GET(cuerpo=False)

        def log_message(self, *args):
            pass

    return ThreadingHTTPServer((equipo, puerto), Salud)


def comprobar(raiz: Path, config: dict) -> int:
    """Lee el almacén y toma y suelta el turno; no toca las cuentas ni envía nada."""
    guardado = almacen.abrir(raiz, config)
    print(f"Almacén: {type(guardado).__name__}. Parado: {guardado.parado()}. Estado: {guardado.estado()}")
    print(f"Registro: {len(guardado.leer('financiacion'))} filas.")
    if guardado.tomar("comprobacion", 1):
        guardado.soltar("comprobacion")
        print("Turno: libre.")
    else:
        print("Turno: lo tiene otro Nexa.")
    return 0


def servir(raiz: Path, config: dict) -> None:
    intervalo = config["automatico"]["intervalo_s"]
    hijos: list[subprocess.Popen] = []

    def lanzar(*args, **kwargs):
        hijos.append(subprocess.Popen(*args, **kwargs))
        return hijos[-1]

    proceso.latido(raiz).unlink(missing_ok=True)
    vigilante = threading.Thread(
        target=proceso.vigilar, args=(raiz, intervalo, proceso.avisador(raiz)),
        kwargs={"lanzar": lanzar, "orden": ("-m", "nexa.nube", "operar")}, daemon=True,
    )

    def apagar(*_):
        for hijo in hijos[-1:]:
            hijo.terminate()
            try:
                hijo.wait(timeout=20)
            except subprocess.TimeoutExpired:
                hijo.kill()
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, apagar)
    web = servidor(raiz, int(os.environ.get("PORT", "10000")), intervalo, lambda: not vigilante.is_alive())
    vigilante.start()
    print(f"Sirviendo /salud en el puerto {web.server_port}.", flush=True)
    web.serve_forever()


def main() -> None:
    config = configuracion(RAIZ)
    orden = sys.argv[1] if len(sys.argv) > 1 else "servir"
    if orden == "operar":
        raise SystemExit(proceso.operar(RAIZ, config))
    if orden == "comprobar":
        raise SystemExit(comprobar(RAIZ, config))
    if orden != "servir":
        raise SystemExit("Órdenes: servir, operar, comprobar.")
    servir(RAIZ, config)


if __name__ == "__main__":
    main()
