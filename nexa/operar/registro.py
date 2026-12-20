"""Registro de lo que hace Nexa en automático, un archivo por candidata (datos/operar/registro/)."""

import json
from datetime import UTC, datetime
from pathlib import Path


def carpeta(raiz: Path) -> Path:
    return raiz / "datos" / "operar" / "registro"


def anotar(raiz: Path, candidata: str, momento: float, tipo: str, **datos) -> None:
    carpeta(raiz).mkdir(parents=True, exist_ok=True)
    fila = {"momento": datetime.fromtimestamp(momento, UTC).isoformat(timespec="seconds"), "tipo": tipo, **datos}
    with (carpeta(raiz) / f"{candidata}.jsonl").open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")


def leer(raiz: Path, candidata: str) -> list[dict]:
    archivo = carpeta(raiz) / f"{candidata}.jsonl"
    if not archivo.is_file():
        return []
    filas = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        try:
            filas.append(json.loads(linea))
        except ValueError:  # Una línea a medias si el equipo se apagó escribiendo.
            continue
    return filas
