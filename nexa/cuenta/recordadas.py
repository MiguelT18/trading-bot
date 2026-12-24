"""Las sesiones que se pidió recordar, en un archivo fuera del proyecto para que sigan tras reiniciar la API."""

import hashlib
import json
import os
from pathlib import Path


def archivo_de_sesiones() -> Path:
    """En el perfil del usuario: ni en el repositorio ni en una carpeta que se sincronice. `NEXA_SESIONES` lo cambia."""
    if ruta := os.environ.get("NEXA_SESIONES"):
        return Path(ruta)
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "Zentora" / "sesiones.json" if base else Path.home() / ".zentora" / "sesiones.json"


class Recordadas:
    """Por cada sesión, lo justo para rehacerla. Se indexa por el resumen del identificador, no por él."""

    def __init__(self, archivo: Path):
        self.archivo = archivo

    def _leer(self) -> dict:
        try:
            datos = json.loads(self.archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return datos if isinstance(datos, dict) else {}

    def _escribir(self, datos: dict) -> None:
        try:
            self.archivo.parent.mkdir(parents=True, exist_ok=True)
            temporal = self.archivo.with_suffix(".tmp")
            temporal.touch(mode=0o600)
            temporal.write_text(json.dumps(datos), encoding="utf-8")
            os.replace(temporal, self.archivo)
        except OSError:
            print("No se pudo guardar la sesión: habrá que volver a entrar al reiniciar.", flush=True)

    @staticmethod
    def _clave(identificador: str) -> str:
        return hashlib.sha256(identificador.encode()).hexdigest()

    def leer(self, identificador: str) -> dict | None:
        return self._leer().get(self._clave(identificador))

    def guardar(self, identificador: str, fila: dict, ahora: float) -> None:
        vivas = {k: v for k, v in self._leer().items() if isinstance(v, dict) and v.get("fin", 0) > ahora}
        self._escribir({**vivas, self._clave(identificador): fila})

    def de_otras(self, identificador: str, es_suya, cambios: dict | None) -> None:
        """Cambia las demás filas de la misma persona o, sin cambios, las quita."""
        datos, propia, nuevas = self._leer(), self._clave(identificador), {}
        for clave, fila in datos.items():
            if clave == propia or not isinstance(fila, dict) or not es_suya(fila):
                nuevas[clave] = fila
            elif cambios is not None:
                nuevas[clave] = {**fila, **cambios}
        if nuevas != datos:
            self._escribir(nuevas)

    def olvidar(self, identificador: str) -> None:
        datos = self._leer()
        if datos.pop(self._clave(identificador), None) is not None:
            self._escribir(datos)
