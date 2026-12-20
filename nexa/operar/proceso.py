"""El proceso que corre el bucle y el vigilante que lo reinicia si se cae, avisando al celular (ntfy)."""

import socket
import subprocess
import sys
import time
import traceback
import urllib.request
from pathlib import Path

from nexa.operar import cuentas
from nexa.operar.bucle import Bucle
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import SALIDA_BLOQUEO, Bloqueo, leer_env

CERROJO = 8766  # Puerto local que impide dos bucles a la vez (duplicarían órdenes).


def latido(raiz: Path) -> Path:
    return raiz / "datos" / "operar" / "latido"


def avisador(raiz: Path, abrir=urllib.request.urlopen):
    """Función que manda un texto al celular. Sin NTFY_TOPIC solo lo imprime. No lleva saldos ni claves."""
    tema = leer_env(raiz / ".env", ("NTFY_TOPIC",)).get("NTFY_TOPIC")

    def avisar(texto: str) -> None:
        print(texto, flush=True)
        if tema:
            try:
                abrir(urllib.request.Request(f"https://ntfy.sh/{tema}", data=texto.encode(), method="POST"), timeout=10)
            except OSError:
                print("No se pudo enviar el aviso al celular.", flush=True)

    return avisar


def anotar_caida(raiz: Path) -> None:
    """Añade el error que está saltando a datos/operar/errores.log."""
    archivo = raiz / "datos" / "operar" / "errores.log"
    archivo.parent.mkdir(parents=True, exist_ok=True)
    with archivo.open("a", encoding="utf-8") as salida:
        salida.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\n{traceback.format_exc()}\n")


def operar(raiz: Path, config: dict) -> int:
    cerrojo = socket.socket()
    try:
        cerrojo.bind(("127.0.0.1", CERROJO))
    except OSError:
        print("Ya hay un Nexa operando en este equipo.", flush=True)
        return SALIDA_BLOQUEO
    avisar = avisador(raiz)
    try:
        bucle = Bucle(raiz, config, cuentas.abrir(raiz, config), avisar)
    except Bloqueo as error:
        avisar(f"Nexa no arranca: {error}")
        return SALIDA_BLOQUEO
    print(f"Nexa en automático (cuentas de práctica): {', '.join(bucle.cuentas)}. Ctrl+C para salir.", flush=True)
    latido(raiz).parent.mkdir(parents=True, exist_ok=True)
    fallos = 0
    try:
        while True:
            try:
                bucle.ciclo()
                fallos = 0
            except ErrorCuenta as error:
                fallos += 1
                print(error, flush=True)
                if fallos == 3:
                    avisar("Nexa lleva tres ciclos seguidos sin poder leer las cuentas.")
            latido(raiz).write_text(str(time.time()), encoding="utf-8")
            time.sleep(config["automatico"]["intervalo_s"])
    except KeyboardInterrupt:
        return 0
    except Exception:
        anotar_caida(raiz)  # La consola del proceso se pierde al reiniciar.
        raise
    finally:
        cerrojo.close()


def vigilar(raiz: Path, intervalo: int, avisar, lanzar=subprocess.Popen, dormir=time.sleep, reloj=time.time) -> int:
    """Lanza `python -m nexa operar` y lo vuelve a lanzar si se cae o se queda colgado."""
    espera = 10
    while True:
        inicio = reloj()
        proceso = lanzar([sys.executable, "-m", "nexa", "operar"], cwd=raiz)
        while proceso.poll() is None:
            dormir(10)
            ultimo = latido(raiz).stat().st_mtime if latido(raiz).exists() else 0
            if reloj() - max(inicio, ultimo) > max(3 * intervalo, 600):
                avisar("Nexa no responde: se reinicia.")
                proceso.kill()
                break
        codigo = proceso.wait()
        if codigo == 0:
            return 0
        if codigo == SALIDA_BLOQUEO:
            avisar("Nexa no puede arrancar; el vigilante se detiene. Mira la consola.")
            return codigo
        espera = 10 if reloj() - inicio > 3600 else espera
        avisar(f"Nexa se cayó (código {codigo}). Se reinicia en {espera} s.")
        dormir(espera)
        espera = min(espera * 2, 300)
