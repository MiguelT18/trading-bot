"""Pruebas de los planes de entrada: dónde quedan, cuándo no se propone nada y la tendencia."""

from nexa.analisis import planes

VELAS = [{"high": 101.0, "low": 99.0, "close": 100.0}] * 10


def zona(lado, precio, margen=0.5):
    return {"tipo": "zona", "lado": lado, "precio": precio, "margen": margen}


def proponer(dibujos, mayor="alcista", spread=0.0):
    return planes.proponer(dibujos, VELAS, [{"temporalidad": "1H", "direccion": mayor}], "15m", spread, 2)


def test_solo_propone_cuando_se_pide_una_entrada():
    for pregunta in ("¿Dónde podría entrar?", "¿Compro ahora?", "¿Y para vender?", "¿Qué hago?", "Dame un plan"):
        assert planes.pide_entrada(pregunta), pregunta
    for pregunta in ("¿Cómo está la tendencia?", "Explícame las zonas de liquidez", "¿Qué ves en el gráfico?",
                     "¿Qué pasa con mi stop?", "¿Hay presión compradora o vendedores?"):
        assert not planes.pide_entrada(pregunta), pregunta


def test_tres_perfiles_en_cada_direccion():
    lista = proponer([zona("abajo", 96.0), zona("arriba", 110.0), zona("arriba", 104.0), zona("abajo", 90.0)])
    compras = {p["perfil"]: p for p in lista if p["direccion"] == "compra"}
    assert list(compras) == ["conservador", "prudente", "agresivo"]
    # La holgura es la vela típica (2), mayor que el margen de la zona.
    assert (compras["prudente"]["entrada"], compras["prudente"]["stop"]) == (96.0, 94.0)
    assert (compras["conservador"]["stop"], compras["agresivo"]["entrada"]) == (92.0, 100.0)
    assert compras["agresivo"]["objetivo"] == 104.0 or compras["agresivo"]["objetivo"] == 110.0
    assert compras["prudente"]["tendencia"] == "a favor"
    assert {p["tendencia"] for p in lista if p["direccion"] == "venta"} == {"en contra"}


def test_no_propone_si_se_arriesga_mas_de_lo_que_se_gana():
    assert proponer([zona("abajo", 99.0), zona("arriba", 100.5)]) == []


def test_busca_el_siguiente_objetivo_que_compense():
    lista = proponer([zona("abajo", 96.0), zona("arriba", 97.0), zona("arriba", 108.0)])
    assert {p["objetivo"] for p in lista if p["direccion"] == "compra"} == {108.0}


def test_el_spread_cuenta_en_lo_que_hay_que_acertar():
    base = [zona("abajo", 96.0), zona("arriba", 110.0)]
    sin, con = (next(p for p in proponer(base, spread=s) if p["perfil"] == "prudente") for s in (0.0, 1.0))
    assert con["acierto_minimo_pct"] > sin["acierto_minimo_pct"]


def test_sin_zonas_no_hay_planes():
    assert proponer([]) == []
