"""Pruebas del versionado y de la validación de commits (scripts/versiones.py)."""

import shutil
import subprocess

import pytest

from scripts import versiones


@pytest.mark.parametrize(
    "mensaje",
    [
        "feat(backtest): añadir costes de MT5",
        "fix: corregir el cálculo del swap",
        "docs(plan): describir la etapa 7\n\nCuerpo con el porqué.",
        "refactor(estrategia)!: separar la liquidez por temporalidad",
        "chore(version): publicar 0.19.0\n# comentario de git",
        "Merge branch 'main' of github.com:x/y",
    ],
)
def test_acepta_mensajes_validos(mensaje):
    assert versiones.errores_mensaje(mensaje) == []


@pytest.mark.parametrize(
    "mensaje",
    [
        "",
        "# solo comentarios",
        "Añadir costes de MT5",
        "feature: añadir costes",
        "feat(Backtest): añadir costes",
        "feat:añadir costes",
        "feat: Añadir costes",
        "feat: añadir costes.",
        "feat: " + "x" * 80,
        "feat: añadir costes\ncuerpo sin línea en blanco",
    ],
)
def test_rechaza_mensajes_invalidos(mensaje):
    assert versiones.errores_mensaje(mensaje)


@pytest.mark.parametrize(
    ("mensaje", "cambio"),
    [
        ("feat: algo", "menor"),
        ("fix(api): algo", "parche"),
        ("perf: algo", "parche"),
        ("docs: algo", ""),
        ("feat!: algo", "mayor"),
        ("refactor: algo\n\nBREAKING CHANGE: otra config", "mayor"),
        ("sin formato", ""),
    ],
)
def test_tipo_de_cambio(mensaje, cambio):
    assert versiones.tipo_de_cambio(mensaje) == cambio


@pytest.mark.parametrize(
    ("actual", "mensajes", "esperada"),
    [
        ("0.18.0", ["fix: a", "docs: b"], "0.18.1"),
        ("0.18.3", ["fix: a", "feat: b"], "0.19.0"),
        ("0.18.3", ["feat!: a"], "0.19.0"),
        ("1.2.3", ["feat!: a", "fix: b"], "2.0.0"),
        ("1.2.3", ["docs: a", "test: b"], None),
    ],
)
def test_siguiente_version(actual, mensajes, esperada):
    assert versiones.siguiente_version(actual, mensajes) == esperada


@pytest.fixture
def repo(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git no está instalado")

    def git(*argumentos):
        subprocess.run(["git", *argumentos], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    git("config", "user.email", "prueba@example.com")
    git("config", "user.name", "Prueba")
    git("config", "commit.gpgsign", "false")
    git("config", "tag.gpgsign", "false")
    (tmp_path / "api/zentora").mkdir(parents=True)

    def publicar(version, mensaje):
        (tmp_path / "api/zentora/__init__.py").write_text(
            f'"""Bot."""\n\n__version__ = "{version}"\n', encoding="utf-8"
        )
        (tmp_path / "CHANGELOG.md").write_text(f"# Cambios\n\n## [{version}]\n", encoding="utf-8")
        git("add", ".")
        git("commit", "-q", "-m", mensaje)

    publicar("0.18.0", "feat: inicio")
    git("tag", "-a", "v0.18.0", "-m", "v0.18.0")
    return tmp_path, publicar


def test_comprueba_la_version_segun_los_commits(repo):
    raiz, publicar = repo
    publicar("0.18.1", "feat(plan): añadir etapas")
    assert any("0.19.0" in p for p in versiones.problemas_version(raiz))
    publicar("0.19.0", "chore(version): publicar 0.19.0")
    assert versiones.problemas_version(raiz) == []


def test_detecta_versiones_distintas_y_nada_que_publicar(repo):
    raiz, _ = repo
    (raiz / "CHANGELOG.md").write_text("## [0.17.0]\n", encoding="utf-8")
    problemas = versiones.problemas_version(raiz)
    assert any("0.17.0" in p for p in problemas)
    assert any("no hay commits" in p for p in problemas)


def test_etiquetar_crea_la_etiqueta(repo, capsys):
    raiz, publicar = repo
    publicar("0.18.1", "fix: corregir algo")
    assert versiones.main(["etiquetar"], raiz) == 0
    assert versiones.ultima_etiqueta(raiz) == "v0.18.1"
    assert versiones.main(["siguiente"], raiz) == 0
    assert "Nada que publicar" in capsys.readouterr().out


def test_validar_desde_archivo(tmp_path):
    archivo = tmp_path / "MSG"
    archivo.write_text("feat: algo bien\n", encoding="utf-8")
    assert versiones.main(["validar", str(archivo)], tmp_path) == 0
    archivo.write_text("algo mal\n", encoding="utf-8")
    assert versiones.main(["validar", str(archivo)], tmp_path) == 1
