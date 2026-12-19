"""Valida los mensajes de commit (Conventional Commits) y calcula y etiqueta las versiones.

Uso: python scripts/versiones.py validar <archivo> | siguiente | comprobar | etiquetar
Solo usa la librería estándar. Reglas en AGENTS.md (DEC-031).
"""

import re
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSION_PY = "api/zentora/__init__.py"
CHANGELOG = "CHANGELOG.md"
TIPOS = (
    "feat", "fix", "perf", "refactor", "docs", "test",
    "build", "ci", "chore", "style", "revert",
)
LARGO_MAXIMO = 72
CABECERA = re.compile(
    rf"^(?P<tipo>{'|'.join(TIPOS)})(?:\((?P<ambito>[a-z0-9][a-z0-9-]*)\))?"
    r"(?P<rompe>!)?: (?P<descripcion>\S.*)$"
)
AUTOMATICOS = ("Merge ", 'Revert "', "fixup! ", "squash! ")
VERSION = re.compile(r"(\d+)\.(\d+)\.(\d+)")
VERSION_EN_PY = re.compile(r'^__version__ = "(\d+\.\d+\.\d+)"$', re.MULTILINE)
VERSION_EN_CHANGELOG = re.compile(r"^## \[(\d+\.\d+\.\d+)\]", re.MULTILINE)


def lineas_utiles(mensaje: str) -> list[str]:
    """Líneas del mensaje sin los comentarios que añade git."""
    lineas = []
    for linea in mensaje.splitlines():
        if linea.startswith("# ------------------------ >8"):
            break
        if not linea.startswith("#"):
            lineas.append(linea.rstrip())
    while lineas and not lineas[-1]:
        lineas.pop()
    return lineas


def errores_mensaje(mensaje: str) -> list[str]:
    """Problemas de un mensaje de commit; lista vacía si es válido."""
    lineas = lineas_utiles(mensaje)
    if not lineas or not lineas[0]:
        return ["El mensaje está vacío."]
    cabecera = lineas[0]
    if cabecera.startswith(AUTOMATICOS):
        return []
    errores = []
    encaje = CABECERA.match(cabecera)
    if not encaje:
        errores.append(
            "La primera línea debe ser `tipo(ámbito): descripción` o `tipo: descripción`, "
            f"con tipo en {', '.join(TIPOS)}. Ejemplo: `feat(backtest): añadir costes de MT5`."
        )
    else:
        descripcion = encaje["descripcion"]
        if descripcion[0].isupper():
            errores.append("La descripción empieza en minúscula.")
        if descripcion.endswith("."):
            errores.append("La descripción no termina en punto.")
    if len(cabecera) > LARGO_MAXIMO:
        errores.append(f"La primera línea tiene {len(cabecera)} caracteres (máx. {LARGO_MAXIMO}).")
    if len(lineas) > 1 and lineas[1]:
        errores.append("Deja una línea en blanco entre la primera línea y el cuerpo.")
    return errores


def tipo_de_cambio(mensaje: str) -> str:
    """'mayor', 'menor', 'parche' o '' según el mensaje de un commit."""
    lineas = lineas_utiles(mensaje)
    encaje = CABECERA.match(lineas[0]) if lineas else None
    if not encaje:
        return ""
    cuerpo = "\n".join(lineas[1:])
    if encaje["rompe"] or re.search(r"^BREAKING[ -]CHANGE: ", cuerpo, re.MULTILINE):
        return "mayor"
    if encaje["tipo"] == "feat":
        return "menor"
    if encaje["tipo"] in ("fix", "perf"):
        return "parche"
    return ""


def siguiente_version(actual: str, mensajes: list[str]) -> str | None:
    """Versión que toca según SemVer, o None si ningún commit publica nada.

    Mientras la versión sea 0.x, un cambio incompatible sube la cifra menor.
    """
    mayor, menor, parche = map(int, VERSION.fullmatch(actual).groups())
    cambios = {tipo_de_cambio(mensaje) for mensaje in mensajes}
    if "mayor" in cambios:
        return f"{mayor + 1}.0.0" if mayor >= 1 else f"0.{menor + 1}.0"
    if "menor" in cambios:
        return f"{mayor}.{menor + 1}.0"
    if "parche" in cambios:
        return f"{mayor}.{menor}.{parche + 1}"
    return None


def _git(raiz: Path, *argumentos: str) -> str:
    resultado = subprocess.run(
        ["git", *argumentos], cwd=raiz, capture_output=True, check=True
    )
    return resultado.stdout.decode("utf-8")


def ultima_etiqueta(raiz: Path) -> str | None:
    etiquetas = _git(raiz, "tag", "--list", "v*", "--sort=-v:refname").split()
    validas = [e for e in etiquetas if VERSION.fullmatch(e[1:])]
    return validas[0] if validas else None


def mensajes_desde(raiz: Path, etiqueta: str | None) -> list[str]:
    rango = [f"{etiqueta}..HEAD"] if etiqueta else ["HEAD"]
    salida = _git(raiz, "log", "--format=%B%x00", *rango)
    return [m.strip() for m in salida.split("\0") if m.strip()]


def version_declarada(raiz: Path) -> tuple[str | None, str | None]:
    """Versión de api/zentora/__init__.py y la primera del CHANGELOG."""
    en_py = VERSION_EN_PY.search((raiz / VERSION_PY).read_text(encoding="utf-8"))
    en_log = VERSION_EN_CHANGELOG.search((raiz / CHANGELOG).read_text(encoding="utf-8"))
    return (en_py[1] if en_py else None), (en_log[1] if en_log else None)


def problemas_version(raiz: Path) -> list[str]:
    """Comprueba que la versión declarada sea la que toca según los commits."""
    en_py, en_log = version_declarada(raiz)
    problemas = []
    if en_py is None:
        problemas.append(f'Falta `__version__ = "X.Y.Z"` en {VERSION_PY}.')
    if en_log is None:
        problemas.append(f"Falta una sección `## [X.Y.Z]` en {CHANGELOG}.")
    if problemas:
        return problemas
    if en_py != en_log:
        problemas.append(f"{VERSION_PY} dice {en_py} y {CHANGELOG} dice {en_log}.")
    etiqueta = ultima_etiqueta(raiz)
    if etiqueta is None:
        return problemas
    esperada = siguiente_version(etiqueta[1:], mensajes_desde(raiz, etiqueta))
    if esperada is None:
        problemas.append(f"Desde {etiqueta} no hay commits feat, fix, perf ni incompatibles.")
    elif en_py != esperada:
        problemas.append(f"Según los commits desde {etiqueta}, la versión es {esperada}, no {en_py}.")
    return problemas


def main(argumentos: list[str], raiz: Path = RAIZ) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    orden = argumentos[0] if argumentos else ""
    if orden == "validar" and len(argumentos) == 2:
        errores = errores_mensaje(Path(argumentos[1]).read_text(encoding="utf-8"))
        for error in errores:
            print(f"Commit rechazado: {error}", file=sys.stderr)
        return 1 if errores else 0
    if orden == "siguiente":
        etiqueta = ultima_etiqueta(raiz)
        actual = etiqueta[1:] if etiqueta else version_declarada(raiz)[0] or "0.0.0"
        nueva = siguiente_version(actual, mensajes_desde(raiz, etiqueta))
        print(nueva or f"Nada que publicar desde {etiqueta or 'el inicio'}.")
        return 0
    if orden in ("comprobar", "etiquetar"):
        problemas = problemas_version(raiz)
        for problema in problemas:
            print(problema, file=sys.stderr)
        if problemas:
            return 1
        version = version_declarada(raiz)[0]
        if orden == "etiquetar":
            _git(raiz, "tag", "-a", f"v{version}", "-m", f"Versión {version}")
            print(f"Etiqueta v{version} creada. Súbela con `git push --follow-tags`.")
        else:
            print(f"Versión {version} correcta.")
        return 0
    print(__doc__, file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
