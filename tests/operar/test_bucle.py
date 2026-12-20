"""Pruebas del bucle automático y del vigilante, con cuentas simuladas."""

from pathlib import Path

import pytest
import yaml

from nexa.operar import parada, proceso, registro
from nexa.operar.bucle import Bucle
from nexa.operar.ordenes import Abierta, Ejecucion, ErrorCuenta

CONFIG = yaml.safe_load((Path(__file__).parents[2] / "config.yaml").read_text(encoding="utf-8"))


class Cuenta:
    def __init__(self, efectivo, posiciones=()):
        self.efectivo, self.libro = efectivo, dict(posiciones)
        self.simbolos = ["BTCUSDT", "ETHUSDT"]
        self.enviadas, self.falla, self.pendientes = [], False, []

    def saldo(self):
        return self.efectivo

    def posiciones(self):
        return dict(self.libro)

    def precio(self, simbolo):
        return 100.0

    def abiertas(self):
        return self.pendientes

    def redondear(self, simbolo, cantidad, precio=None):
        return int(cantidad * 100 + 1e-9) / 100

    def enviar(self, simbolo, lado, cantidad, id_cliente, reducir=False):
        if self.falla:
            raise ErrorCuenta("rechazada")
        self.enviadas.append((simbolo, lado, cantidad))
        self.libro[simbolo] = round(self.libro.get(simbolo, 0) + (cantidad if lado == "BUY" else -cantidad), 8)
        return Ejecucion("1", cantidad, 100.1, {"USDT": 0.01})

    def cobros(self, desde):
        return []


def bucle(tmp_path, contado=None, futuros=None):
    cuentas = {"contado": contado or Cuenta(5000), "futuros": futuros or Cuenta(5000)}
    return Bucle(tmp_path, CONFIG, cuentas, avisar=lambda t: None, reloj=lambda: 1_800_000_000.0)


def test_abre_la_pareja_una_sola_vez_y_la_registra(tmp_path):
    b = bucle(tmp_path)
    b.ciclo()
    # 0,5 % de 10 000 = 50 USD de riesgo; con 10 % + 0,2 % de distancia son 490 USD: 4,9 unidades a 100.
    assert b.cuentas["contado"].libro == {"BTCUSDT": 4.9, "ETHUSDT": 4.9}
    assert b.cuentas["futuros"].libro == {"BTCUSDT": -4.9, "ETHUSDT": -4.9}
    b.ciclo()
    assert len(b.cuentas["contado"].enviadas) == 2 and len(b.cuentas["futuros"].enviadas) == 2
    ordenes = [f for f in registro.leer(tmp_path, "financiacion") if f["tipo"] == "orden"]
    assert len(ordenes) == 4
    compra = ordenes[0]
    assert compra["deslizamiento_pb"] == pytest.approx(10) and compra["comision_usdt"] == 0.01


def test_vende_lo_que_sobra_de_la_testnet_antes_de_abrir(tmp_path):
    b = bucle(tmp_path, contado=Cuenta(5000, {"BTCUSDT": 50.0}))
    b.ciclo()
    assert b.cuentas["contado"].enviadas[0] == ("BTCUSDT", "SELL", 45.1)
    assert b.cuentas["futuros"].libro["BTCUSDT"] == -4.9


def test_si_falla_el_contado_no_vende_el_perpetuo(tmp_path):
    contado = Cuenta(5000)
    contado.falla = True
    b = bucle(tmp_path, contado=contado)
    b.ciclo()
    assert b.cuentas["futuros"].enviadas == []


@pytest.mark.parametrize("moneda_sin_cubrir", ["fallo_de_futuros", "perdida_del_dia", "desaparece_el_corto"])
def test_ninguna_pata_se_queda_sola(tmp_path, moneda_sin_cubrir):
    b, avisos = bucle(tmp_path), []
    b.avisar = avisos.append
    contado, futuros = b.cuentas["contado"], b.cuentas["futuros"]
    if moneda_sin_cubrir == "fallo_de_futuros":
        futuros.falla = True
    else:
        contado.libro = {"BTCUSDT": 4.9, "ETHUSDT": 4.9}
        if moneda_sin_cubrir == "perdida_del_dia":
            b._saldo_del_dia(10_300)
        else:
            futuros.falla = True  # Si respondiera, lo correcto sería reponer el corto.
    b.ciclo()
    assert contado.libro == {"BTCUSDT": 0, "ETHUSDT": 0}
    assert any("sin cubrir" in a for a in avisos)
    enviadas = len(contado.enviadas)
    b.ciclo()  # El mismo día no lo reintenta.
    assert len(contado.enviadas) == enviadas


def test_si_desaparece_el_corto_y_futuros_responde_se_repone(tmp_path):
    b = bucle(tmp_path, contado=Cuenta(5000, {"BTCUSDT": 4.9, "ETHUSDT": 4.9}))
    b.ciclo()
    assert b.cuentas["futuros"].libro == {"BTCUSDT": -4.9, "ETHUSDT": -4.9}
    assert b.cuentas["contado"].enviadas == []


def test_con_una_orden_pendiente_no_repite(tmp_path):
    contado = Cuenta(5000)
    contado.pendientes = [Abierta("1", "BTCUSDT", "BUY", 1, False)]
    b = bucle(tmp_path, contado=contado)
    b.ciclo()
    assert [s for s, *_ in b.cuentas["futuros"].enviadas] == ["ETHUSDT"]


def test_una_posicion_ajena_o_la_perdida_del_dia_no_dejan_abrir(tmp_path):
    b = bucle(tmp_path, futuros=Cuenta(5000, {"DOGEUSDT": 1.0}))
    b.ciclo()
    assert b.cuentas["contado"].enviadas == []
    assert registro.leer(tmp_path, "financiacion")[-1]["motivo"] == "posicion_desconocida"
    b = bucle(tmp_path / "otro")
    b._saldo_del_dia(10_300)  # Ahora hay 10 000: se ha perdido más del 2 %.
    b.ciclo()
    assert b.cuentas["contado"].enviadas == []


def test_con_la_marca_de_parada_no_hace_nada(tmp_path):
    parada.activar(tmp_path)
    b = bucle(tmp_path)
    b.ciclo()
    assert b.cuentas["contado"].enviadas == []


class Proceso:
    def __init__(self, codigo):
        self.codigo, self.muerto = codigo, False

    def poll(self):
        return self.codigo

    def wait(self):
        return 1 if self.muerto else self.codigo

    def kill(self):
        self.muerto = True


def vigilar(tmp_path, procesos, **cambios):
    avisos, cola = [], list(procesos)
    codigo = proceso.vigilar(tmp_path, 300, avisos.append, lanzar=lambda *a, **k: cola.pop(0),
                             dormir=lambda s: None, **cambios)
    return codigo, avisos, cola


def test_reinicia_si_se_cae_y_para_si_hay_bloqueo(tmp_path):
    codigo, avisos, cola = vigilar(tmp_path, [Proceso(1), Proceso(1), Proceso(3)])
    assert codigo == 3 and not cola
    assert "10 s" in avisos[0] and "20 s" in avisos[1]


def test_mata_el_que_se_queda_colgado(tmp_path):
    colgado = Proceso(None)
    horas = iter(range(0, 100_000, 500))
    _, avisos, _ = vigilar(tmp_path, [colgado, Proceso(0)], reloj=lambda: next(horas))
    assert colgado.muerto and "no responde" in avisos[0]


def test_el_aviso_va_a_ntfy_con_el_tema_del_env(tmp_path, monkeypatch):
    monkeypatch.delenv("NTFY_TOPIC", raising=False)
    (tmp_path / ".env").write_text("NTFY_TOPIC=tema-largo\n", encoding="utf-8")
    enviados = []
    proceso.avisador(tmp_path, abrir=lambda p, timeout: enviados.append(p))("hola")
    assert enviados[0].full_url == "https://ntfy.sh/tema-largo" and enviados[0].data == b"hola"


def test_una_caida_queda_escrita(tmp_path):
    try:
        raise KeyError("avgPrice")
    except KeyError:
        proceso.anotar_caida(tmp_path)
    assert "avgPrice" in (tmp_path / "datos" / "operar" / "errores.log").read_text(encoding="utf-8")
