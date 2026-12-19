"""Mantiene al día el contexto del proyecto para los agentes de IA.

Uso: python scripts/contexto.py actualizar | comprobar [--commit] | hook
Solo usa la librería estándar.
"""

import ast
import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETAS_CODIGO = ("nexa", "scripts", "tests")
ARCHIVOS_VIGILADOS = ("config.yaml",)
IGNORADAS = {"__pycache__", ".pytest_cache", ".ruff_cache"}
ESTADO = "docs/estado.md"
ARQUITECTURA = "docs/06-arquitectura.md"
INICIO = "<!-- mapa:inicio -->"
FIN = "<!-- mapa:fin -->"


def proposito(archivo: Path) -> str:
    """Primera línea del docstring de un módulo, o cadena vacía."""
    try:
        docstring = ast.get_docstring(ast.parse(archivo.read_text(encoding="utf-8-sig")))
    except (OSError, SyntaxError, ValueError):
        return ""
    return docstring.strip().splitlines()[0] if docstring and docstring.strip() else ""


def _recorrer(carpeta: Path, nivel: int):
    inicial = carpeta / "__init__.py"
    descripcion = proposito(inicial) if inicial.is_file() else ""
    yield "  " * nivel + carpeta.name + "/", descripcion
    for hijo in sorted(carpeta.iterdir(), key=lambda p: (p.is_dir(), p.name)):
        if hijo.is_dir():
            if hijo.name not in IGNORADAS:
                yield from _recorrer(hijo, nivel + 1)
        elif hijo.suffix == ".py" and hijo.name != "__init__.py":
            yield "  " * (nivel + 1) + hijo.name, proposito(hijo)


def generar_mapa(raiz: Path) -> str:
    filas = [
        fila
        for nombre in CARPETAS_CODIGO
        if (raiz / nombre).is_dir()
        for fila in _recorrer(raiz / nombre, 0)
    ]
    ancho = max((len(ruta) for ruta, _ in filas), default=0) + 2
    lineas = [f"{ruta:<{ancho}}{descripcion}".rstrip() for ruta, descripcion in filas]
    return "\n".join(["```", *lineas, "```"])


def _documento_con_mapa(raiz: Path) -> tuple[str, str]:
    """Devuelve el documento de arquitectura actual y como debería quedar."""
    actual = (raiz / ARQUITECTURA).read_text(encoding="utf-8")
    antes, hay_inicio, resto = actual.partition(INICIO)
    _, hay_fin, despues = resto.partition(FIN)
    if not (hay_inicio and hay_fin):
        raise ValueError(f"Faltan los marcadores {INICIO} y {FIN} en {ARQUITECTURA}")
    return actual, f"{antes}{INICIO}\n{generar_mapa(raiz)}\n{FIN}{despues}"


def actualizar(raiz: Path) -> bool:
    """Reescribe el mapa. Devuelve True si el documento ha cambiado."""
    actual, nuevo = _documento_con_mapa(raiz)
    if actual == nuevo:
        return False
    (raiz / ARQUITECTURA).write_text(nuevo, encoding="utf-8")
    return True


def _vigilado(ruta: str) -> bool:
    partes = ruta.split("/")
    if IGNORADAS.intersection(partes) or ruta.endswith((".pyc", ".gitkeep")):
        return False
    return partes[0] in CARPETAS_CODIGO or ruta in ARCHIVOS_VIGILADOS


def _git(raiz: Path, *argumentos: str) -> list[str] | None:
    """Salida de git separada por NUL, o None si la carpeta no es un repositorio."""
    if not (raiz / ".git").exists():
        return None
    resultado = subprocess.run(
        ["git", *argumentos], cwd=raiz, capture_output=True, check=True
    )
    return [parte for parte in resultado.stdout.decode("utf-8").split("\0") if parte]


def _candidatos(raiz: Path) -> list[str]:
    """Archivos vigilados que pueden haber cambiado.

    Con Git solo cuentan los cambios sin confirmar, porque las fechas de los archivos
    no son fiables tras un clone o un checkout. Sin Git cuentan todos.
    """
    estado_git = _git(raiz, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    if estado_git is not None:
        rutas = [entrada[3:] for entrada in estado_git]
    else:
        rutas = [p.relative_to(raiz).as_posix() for p in raiz.rglob("*") if p.is_file()]
    return sorted(ruta for ruta in rutas if _vigilado(ruta))


def sin_reflejar(raiz: Path) -> list[str]:
    """Cambios de código posteriores a la última actualización de docs/estado.md."""
    estado = raiz / ESTADO
    candidatos = _candidatos(raiz)
    if not estado.is_file():
        return candidatos
    fecha_estado = estado.stat().st_mtime_ns
    pendientes = []
    for ruta in candidatos:
        archivo = raiz / ruta
        # Un archivo borrado no tiene fecha: se usa la de la carpeta que lo contenía.
        while not archivo.exists():
            archivo = archivo.parent
        if archivo.stat().st_mtime_ns > fecha_estado:
            pendientes.append(ruta)
    return pendientes


def problemas(raiz: Path) -> list[str]:
    encontrados = []
    actual, nuevo = _documento_con_mapa(raiz)
    if actual != nuevo:
        encontrados.append(
            f"El mapa de {ARQUITECTURA} está desfasado: ejecuta "
            "`python scripts/contexto.py actualizar`."
        )
    pendientes = sin_reflejar(raiz)
    if pendientes:
        encontrados.append(
            f"Hay cambios posteriores a {ESTADO}: {', '.join(pendientes)}. Actualiza {ESTADO} "
            "y, si corresponde, los documentos que indica AGENTS.md."
        )
    return encontrados


def problemas_commit(raiz: Path) -> list[str]:
    """Comprobación sobre lo que se va a confirmar."""
    preparados = _git(raiz, "diff", "--cached", "--name-only", "-z", "--no-renames") or []
    encontrados = []
    actual, nuevo = _documento_con_mapa(raiz)
    sin_preparar = _git(raiz, "diff", "--name-only", "-z") or []
    if actual != nuevo or (ARQUITECTURA in sin_preparar and any(map(_vigilado, preparados))):
        encontrados.append(
            f"El mapa no está al día en el commit: ejecuta `python scripts/contexto.py actualizar` "
            f"y añade {ARQUITECTURA}."
        )
    if any(map(_vigilado, preparados)) and ESTADO not in preparados:
        encontrados.append(f"El commit cambia código pero no incluye {ESTADO}.")
    return encontrados


def sin_confirmar(raiz: Path) -> list[str]:
    """Rutas con cambios sin confirmar (los archivos ignorados por .gitignore no cuentan)."""
    estado_git = _git(raiz, "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    return sorted(entrada[3:] for entrada in estado_git or [])


def sin_subir(raiz: Path) -> int:
    """Commits de la rama actual que aún no están en su rama remota (0 si no tiene)."""
    if not (raiz / ".git").exists():
        return 0
    resultado = subprocess.run(
        ["git", "rev-list", "--count", "@{upstream}..HEAD"],
        cwd=raiz,
        capture_output=True,
        check=False,
    )
    if resultado.returncode != 0:
        return 0
    return int(resultado.stdout.decode("utf-8").strip() or 0)


def problemas_al_terminar(raiz: Path) -> list[str]:
    """Trabajo sin confirmar o sin subir: nunca debe quedar al terminar (DEC-032)."""
    encontrados = []
    rutas = sin_confirmar(raiz)
    if rutas:
        encontrados.append(
            f"Hay cambios sin confirmar: {', '.join(rutas)}. Haz commit y push antes de "
            "terminar (AGENTS.md)."
        )
    pendientes = sin_subir(raiz)
    if pendientes:
        encontrados.append(
            f"Hay {pendientes} commit(s) sin subir. Haz `git push --follow-tags` antes de "
            "terminar (AGENTS.md)."
        )
    return encontrados


def hook(raiz: Path, entrada: dict) -> list[str]:
    """Evento Stop de Claude Code. Solo bloquea la primera vez, para no entrar en bucle."""
    actualizar(raiz)
    if entrada.get("stop_hook_active"):
        return []
    return problemas(raiz) + problemas_al_terminar(raiz)


def main(argumentos: list[str], raiz: Path = RAIZ) -> int:
    sys.stderr.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    orden = argumentos[0] if argumentos else ""
    codigo_error = 1
    if orden == "actualizar":
        print("Mapa actualizado." if actualizar(raiz) else "El mapa ya estaba al día.")
        return 0
    if orden == "comprobar":
        encontrados = problemas_commit(raiz) if "--commit" in argumentos else problemas(raiz)
    elif orden == "hook":
        encontrados = hook(raiz, json.loads(sys.stdin.read() or "{}"))
        codigo_error = 2  # Claude Code devuelve stderr al agente con este código.
    else:
        print(__doc__, file=sys.stderr)
        return 1
    for problema in encontrados:
        print(problema, file=sys.stderr)
    return codigo_error if encontrados else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
