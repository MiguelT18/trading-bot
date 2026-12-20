"""Arranque en un servidor (Render): el vigilante en segundo plano y un /salud por HTTP. Solo Binance Demo.

`python -m nexa.nube` sirve; `operar` es el bucle que lanza el vigilante; `comprobar` prueba el almacén. No importa
el laboratorio ni la app, para que quepa en un servidor pequeño.
"""

import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import yaml

from nexa import __version__
from nexa.operar import almacen, proceso
from nexa.operar.seguridad import leer_env

RAIZ = Path(__file__).resolve().parents[1]
ARRANQUE = 600  # Segundos que puede tardar en dar el primer ciclo.


def configuracion(raiz: Path) -> dict:
    config = yaml.safe_load((raiz / "config.yaml").read_text(encoding="utf-8"))
    config["automatico"]["ibkr"]["activo"] = False  # IBKR queda fuera de este despliegue (DEC-063).
    return config


def _git(raiz: Path, *orden: str) -> str:
    """Salida de git, o vacío si no hay git, no es un repositorio o no responde."""
    try:
        return subprocess.run(["git", *orden], cwd=raiz, capture_output=True, text=True, timeout=20,
                              check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def commit(raiz: Path) -> str:
    """SHA corto de lo que corre: el que da Render, el de git o «local»."""
    return os.environ.get("RENDER_GIT_COMMIT", "")[:7] or _git(raiz, "rev-parse", "--short=7", "HEAD") or "local"


def ultima_etiqueta(raiz: Path) -> str | None:
    """La versión publicada más alta: la de GitHub o, sin red, la de esta copia."""
    texto = _git(raiz, "ls-remote", "--tags", "--refs", "origin", "v*") or _git(raiz, "tag", "--list", "v*")
    versiones = [tuple(map(int, v)) for v in re.findall(r"v(\d+)\.(\d+)\.(\d+)$", texto, re.MULTILINE)]
    return ".".join(map(str, max(versiones))) if versiones else None


def leer_salud(url: str) -> dict | None:
    """Lo que responde el servidor desplegado, también si está mal (503); None si no contesta."""
    try:
        with urllib.request.urlopen(url, timeout=90) as respuesta:  # Sin claves; puede tardar en despertar.
            return json.loads(respuesta.read())
    except urllib.error.HTTPError as error:
        try:
            return json.loads(error.read())
        except ValueError:
            return None
    except (OSError, ValueError):
        return None


def salud(
    raiz: Path, ahora: float, arranque: float, intervalo: int, detenido: bool = False, revision: str = "local"
) -> tuple[int, dict]:
    """Estado, hora del último ciclo, versión y commit. La dirección es pública: nada más."""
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
    return (503 if mal else 200), {"estado": estado, "ultimo_ciclo": hora, "version": __version__, "commit": revision}


def servidor(raiz: Path, puerto: int, intervalo: int, detenido, equipo: str = "0.0.0.0") -> ThreadingHTTPServer:
    arranque, revision = time.time(), commit(raiz)  # Una vez: es lo que se cargó al arrancar.

    class Salud(BaseHTTPRequestHandler):
        def do_GET(self, cuerpo: bool = True):  # Nombre que exige http.server.
            if self.path != "/salud":
                self.send_error(404)
                return
            codigo, datos = salud(raiz, time.time(), arranque, intervalo, detenido(), revision)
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


def comprobar_version(raiz: Path, config: dict, leer=leer_salud, etiqueta=ultima_etiqueta) -> None:
    """Enseña la versión de este equipo y la del servidor, y avisa si no son la última publicada."""
    publicada = etiqueta(raiz)
    print(f"Última versión publicada: {publicada or 'no se pudo saber'}.")
    url = leer_env(raiz / ".env", ("NEXA_SALUD_URL",)).get("NEXA_SALUD_URL", config["automatico"]["salud_url"])
    servidor_remoto = leer(url) if url.startswith("https://") else None
    vistas = [("Este equipo", __version__, commit(raiz))]
    if servidor_remoto is None:
        print(f"AVISO: el servidor no responde en {url}; no se sabe qué versión corre.")
    else:  # Antes de la 0.48.0, /salud no decía la versión.
        vistas.append(("El servidor", servidor_remoto.get("version"), servidor_remoto.get("commit")))
    for quien, version, revision in vistas:
        print(f"{quien}: versión {version or 'sin indicar (anterior a la 0.48.0)'}, commit {revision or '?'}.")
        if publicada and version != publicada:
            print(f"AVISO: {quien.lower()} no corre la última versión publicada ({publicada}).")


def comprobar(raiz: Path, config: dict) -> int:
    """Lee el almacén y toma y suelta el turno; no toca las cuentas ni envía nada."""
    comprobar_version(raiz, config)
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
