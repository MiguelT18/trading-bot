"""Pruebas del arranque en el servidor: /salud, turnos y lo que se despliega."""

import json
import os
import subprocess
import sys
import threading
import urllib.error
import urllib.request

import pytest
import yaml

from nexa import __version__, nube
from nexa.operar import proceso
from nexa.operar.ordenes import ErrorCuenta
from tests.operar.test_bucle import CONFIG

AHORA = 2_000_000_000.0


def latido(raiz, estado, ciclo, edad=0):
    proceso.anotar_latido(raiz, estado, ciclo)
    os.utime(proceso.latido(raiz), (AHORA - edad, AHORA - edad))


@pytest.mark.parametrize("estado, ciclo, edad, desde, codigo, visto", [
    ("activo", AHORA - 60, 60, 3600, 200, "activo"),
    ("parado", AHORA - 60, 60, 3600, 200, "parado"),
    ("en_espera", None, 10, 3600, 200, "en_espera"),
    ("activo", AHORA - 2000, 2000, 3600, 503, "colgado"),
    ("error", AHORA - 60, 0, 3600, 200, "error"),
    ("error", AHORA - 2000, 0, 3600, 503, "error"),
    ("error", None, 0, 3600, 503, "error"),
])
def test_salud(tmp_path, estado, ciclo, edad, desde, codigo, visto):
    latido(tmp_path, estado, ciclo, edad)
    respuesta = nube.salud(tmp_path, AHORA, AHORA - desde, 300)
    assert (respuesta[0], respuesta[1]["estado"]) == (codigo, visto)
    assert set(respuesta[1]) == {"estado", "ultimo_ciclo", "version", "commit"}  # Pública: nada más.


def test_salud_sin_ciclo_todavia_y_con_el_vigilante_detenido(tmp_path):
    esperado = {"estado": "arrancando", "ultimo_ciclo": None, "version": __version__, "commit": "abc1234"}
    assert nube.salud(tmp_path, AHORA, AHORA - 30, 300, revision="abc1234") == (200, esperado)
    assert nube.salud(tmp_path, AHORA, AHORA - 700, 300)[0] == 503
    assert nube.salud(tmp_path, AHORA, AHORA, 300, detenido=True)[0] == 503


def test_el_servidor_solo_ofrece_salud(tmp_path):
    web = nube.servidor(tmp_path, 0, 300, lambda: False, equipo="127.0.0.1")
    threading.Thread(target=web.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{web.server_port}"
    try:
        assert json.load(urllib.request.urlopen(f"{base}/salud"))["estado"] == "arrancando"
        with pytest.raises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(f"{base}/.env")
        assert error.value.code == 404
    finally:
        web.shutdown()


class Guardado:
    def __init__(self, libre=True):
        self.libre, self.tomas = libre, 0

    def tomar(self, dueno, segundos):
        self.tomas += 1
        return self.libre

    def parado(self):
        return False


class Ciclos:
    def __init__(self, falla=False):
        self.hechos, self.falla = 0, falla

    def ciclo(self):
        if self.falla:
            raise ErrorCuenta("sin red")
        self.hechos += 1


def turnos(tmp_path, guardado, ciclos):
    return proceso.Turnos(tmp_path, CONFIG, guardado, lambda: ciclos, lambda t: None, "yo", reloj=lambda: AHORA)


def test_sin_turno_espera_y_no_hace_ciclos(tmp_path):
    guardado, ciclos = Guardado(libre=False), Ciclos()
    t = turnos(tmp_path, guardado, ciclos)
    assert t.paso() == proceso.PULSO and ciclos.hechos == 0
    assert nube.salud(tmp_path, proceso.latido(tmp_path).stat().st_mtime, 0, 300)[1]["estado"] == "en_espera"
    guardado.libre = True
    assert t.paso() == 300 and ciclos.hechos == 1


def test_la_espera_renueva_el_turno(tmp_path):
    guardado = Guardado()
    t = turnos(tmp_path, guardado, Ciclos())
    t.paso()
    dormidos = []
    t.esperar(300, dormir=dormidos.append)
    assert sum(dormidos) == 300 and guardado.tomas == 10


def test_un_fallo_queda_en_el_latido(tmp_path):
    t = turnos(tmp_path, Guardado(), Ciclos(falla=True))
    t.paso()
    assert json.loads(proceso.latido(tmp_path).read_text(encoding="utf-8")) == {"estado": "error", "ciclo": None}


def test_el_servidor_no_carga_el_laboratorio_ni_ibkr():
    codigo = "import sys, nexa.nube; print([m for m in ('numpy','websockets','lightgbm','ib_async') if m in sys.modules])"
    salida = subprocess.run([sys.executable, "-c", codigo], cwd=nube.RAIZ, capture_output=True, text=True, check=True)
    assert salida.stdout.strip() == "[]"


def test_lo_que_se_despliega_no_lleva_secretos():
    servicio = yaml.safe_load((nube.RAIZ / "render.yaml").read_text(encoding="utf-8"))["services"][0]
    assert (servicio["plan"], servicio["region"], servicio["healthCheckPath"]) == ("free", "frankfurt", "/salud")
    con_valor = {v["key"] for v in servicio["envVars"] if "value" in v}
    assert con_valor == {"PYTHON_VERSION", "NEXA_ALMACEN"}
    assert not any("IBKR" in v["key"] for v in servicio["envVars"])
    assert nube.configuracion(nube.RAIZ)["automatico"]["ibkr"]["activo"] is False


def test_el_commit_es_el_de_render_el_de_git_o_local(tmp_path, monkeypatch):
    monkeypatch.setenv("RENDER_GIT_COMMIT", "99a27b6c0ffee")
    assert nube.commit(tmp_path) == "99a27b6"
    monkeypatch.delenv("RENDER_GIT_COMMIT")
    monkeypatch.setattr(nube, "_git", lambda *a: "")
    assert nube.commit(tmp_path) == "local"


def test_la_ultima_etiqueta_se_ordena_por_numero(tmp_path, monkeypatch):
    refs = "a1\trefs/tags/v0.9.0\nb2\trefs/tags/v0.47.1\nc3\trefs/tags/v0.5.2"
    monkeypatch.setattr(nube, "_git", lambda *a: refs)
    assert nube.ultima_etiqueta(tmp_path) == "0.47.1"


@pytest.mark.parametrize("remoto, avisos", [
    ({"version": __version__, "commit": "abc1234"}, 0),
    ({"version": "0.1.0", "commit": "abc1234"}, 1),
    ({"estado": "activo"}, 1),  # Un servidor anterior, sin versión.
    (None, 1),
])
def test_comprobar_avisa_si_no_corre_la_ultima_version(tmp_path, monkeypatch, capsys, remoto, avisos):
    monkeypatch.delenv("NEXA_SALUD_URL", raising=False)
    pedidas = []

    def leer(url):
        pedidas.append(url)
        return remoto

    nube.comprobar_version(tmp_path, CONFIG, leer=leer, etiqueta=lambda raiz: __version__)
    assert capsys.readouterr().out.count("AVISO") == avisos
    assert pedidas == ["https://nexa-practica.onrender.com/salud"]
