"""El proceso que corre el bucle y el vigilante que lo reinicia si se cae, avisando al celular (ntfy)."""

import json
import os
import signal
import socket
import subprocess
import sys
import time
import traceback
import urllib.request
from pathlib import Path

from nexa.operar import almacen, cuentas
from nexa.operar.bucle import TURNO, Bucle
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import SALIDA_BLOQUEO, Bloqueo, leer_env

CERROJO = 8766  # Puerto local que impide dos bucles a la vez (duplicarían órdenes).
PULSO = 30  # Segundos entre renovaciones del turno mientras espera el siguiente ciclo.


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


def anotar_latido(raiz: Path, estado: str, ciclo: float | None) -> None:
    latido(raiz).parent.mkdir(parents=True, exist_ok=True)
    latido(raiz).write_text(json.dumps({"estado": estado, "ciclo": ciclo}), encoding="utf-8")


class Turnos:
    """Un paso del bucle cada vez: toma el turno, hace el ciclo si toca y deja el latido."""

    def __init__(self, raiz: Path, config: dict, guardado, crear_bucle, avisar, dueno: str, reloj=time.time):
        self.raiz, self.guardado, self.crear, self.avisar = raiz, guardado, crear_bucle, avisar
        self.intervalo, self.dueno, self.reloj = config["automatico"]["intervalo_s"], dueno, reloj
        self.bucle, self.ultimo, self.fallos = None, None, 0

    def paso(self) -> float:
        """Devuelve cuántos segundos esperar hasta el siguiente."""
        espera, estado = self.intervalo, "activo"
        try:
            if not self.guardado.tomar(self.dueno, TURNO):
                self.bucle = None  # Cuando vuelva a tocarle, releerá el estado.
                anotar_latido(self.raiz, "en_espera", self.ultimo)
                return PULSO
            self.bucle = self.bucle or self.crear()
            self.bucle.ciclo()
            estado = "parado" if self.guardado.parado() else "activo"
            self.ultimo, self.fallos = self.reloj(), 0
        except ErrorCuenta as error:
            estado = "error"
            self.fallos += 1
            print(error, flush=True)
            if self.fallos == 3:
                self.avisar("Nexa lleva tres ciclos seguidos sin poder leer las cuentas o el almacén.")
        anotar_latido(self.raiz, estado, self.ultimo)
        return espera

    def esperar(self, segundos: float, dormir=time.sleep) -> None:
        """Duerme renovando el turno; si no lo tiene, solo espera."""
        while segundos > 0:
            trozo = min(PULSO, segundos)
            dormir(trozo)
            segundos -= trozo
            if self.bucle and segundos > 0:
                try:
                    self.guardado.tomar(self.dueno, TURNO)
                except ErrorCuenta as error:
                    print(error, flush=True)


def _apagar(*_):
    raise KeyboardInterrupt


def operar(raiz: Path, config: dict) -> int:
    cerrojo = socket.socket()
    try:
        cerrojo.bind(("127.0.0.1", CERROJO))
    except OSError:
        print("Ya hay un Nexa operando en este equipo.", flush=True)
        return SALIDA_BLOQUEO
    avisar = avisador(raiz)
    try:
        guardado = almacen.abrir(raiz, config)
        abiertas = cuentas.abrir(raiz, config)
    except Bloqueo as error:
        avisar(f"Nexa no arranca: {error}")
        return SALIDA_BLOQUEO
    dueno = f"{socket.gethostname()}-{os.getpid()}-{int(time.time())}"
    turnos = Turnos(raiz, config, guardado,
                    lambda: Bucle(raiz, config, abiertas, avisar, almacen=guardado, dueno=dueno), avisar, dueno)
    print(f"Nexa en automático (cuentas de práctica): {', '.join(abiertas)}. Ctrl+C para salir.", flush=True)
    signal.signal(signal.SIGTERM, _apagar)  # Al redesplegar: soltar el turno antes de salir.
    try:
        while True:
            turnos.esperar(turnos.paso())
    except KeyboardInterrupt:
        return 0
    except Exception:
        anotar_caida(raiz)  # La consola del proceso se pierde al reiniciar.
        raise
    finally:
        try:
            guardado.soltar(dueno)
        except ErrorCuenta as error:
            print(f"El turno caducará solo ({error}).", flush=True)
        cerrojo.close()


def vigilar(raiz: Path, intervalo: int, avisar, lanzar=subprocess.Popen, dormir=time.sleep, reloj=time.time,
            orden=("-m", "nexa", "operar")) -> int:
    """Lanza `python -m nexa operar` y lo vuelve a lanzar si se cae o se queda colgado."""
    espera = 10
    while True:
        inicio = reloj()
        proceso = lanzar([sys.executable, *orden], cwd=raiz)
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
