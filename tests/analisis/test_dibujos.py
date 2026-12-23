"""Pruebas de los dibujos automáticos, con velas inventadas."""

from nexa.analisis import dibujos
from nexa.mercado.velas import Vela

PARAMETROS = {
    "giro_bajas": 1, "giro_lineas": 1, "velas_rango": 3, "vida_zona": 100,
    "tolerancia_iguales": 0.25, "tendencia": {"1H": {"n": 4, "umbral": 0.5}},
}


def vela(i, bajo, alto, cierre=None):
    cierre = (bajo + alto) / 2 if cierre is None else cierre
    return Vela(i * 60, cierre, alto, bajo, cierre)


# Un mínimo de giro en 90 (vela 4) que la vela 7 perfora y recupera.
VELAS = [vela(i, *v) for i, v in enumerate(
    [(100, 102), (100, 102), (100, 102), (99, 101), (90, 100), (99, 101), (100, 102), (88, 101, 100), (100, 102)]
)]


def reflejo(velas):
    return [Vela(v.epoch, 200 - v.open, 200 - v.low, 200 - v.high, 200 - v.close) for v in velas]


def test_la_ultima_vela_esta_en_formacion_y_no_cuenta():
    assert dibujos.cerradas(VELAS[:3]) == VELAS[:2]
    assert dibujos.cerradas([]) == []


def test_zona_bajo_un_minimo_hasta_que_se_barre():
    antes = dibujos.dibujar(VELAS[:7], PARAMETROS)
    zona = next(d for d in antes if d["tipo"] == "zona" and d["lado"] == "abajo")
    assert (zona["precio"], zona["desde"], zona["toques"]) == (90, 240, 1)
    despues = dibujos.dibujar(VELAS, PARAMETROS)
    barrida = next(d for d in despues if d["tipo"] == "barrida" and d["lado"] == "abajo")
    assert barrida == {"tipo": "barrida", "lado": "abajo", "hora": 420, "precio": 88, "nivel": 90, "toques": 1}
    assert not any(d["tipo"] == "zona" and d["precio"] == 90 for d in despues)


def test_sobre_los_maximos_es_el_reflejo():
    arriba = [d for d in dibujos.dibujar(reflejo(VELAS), PARAMETROS) if d["lado"] == "arriba"]
    barrida = next(d for d in arriba if d["tipo"] == "barrida")
    assert (barrida["hora"], barrida["precio"], barrida["nivel"]) == (420, 112, 110)


def test_la_zona_sobre_un_maximo_tiene_el_precio_reflejado():
    zonas = [d for d in dibujos.dibujar(reflejo(VELAS[:7]), PARAMETROS) if d["tipo"] == "zona"]
    arriba = next(d for d in zonas if d["lado"] == "arriba")
    assert (arriba["precio"], arriba["desde"], arriba["toques"]) == (110, 240, 1)


def test_solo_las_zonas_mas_cercanas(monkeypatch):
    escalera = []
    for k in range(6):  # Seis mínimos de giro cada vez más altos.
        base = 100 + 10 * k
        escalera += [(base + 5, base + 8), (base, base + 7), (base + 5, base + 8)]
    velas = [vela(i, *v) for i, v in enumerate([(105, 108)] * 3 + escalera)]
    precios = [d["precio"] for d in dibujos.dibujar(velas, PARAMETROS) if d["tipo"] == "zona" and d["lado"] == "abajo"]
    assert precios == [150, 140, 130]


def test_sin_velas_no_dibuja():
    assert dibujos.dibujar([], PARAMETROS) == []


def test_tendencia():
    sube = [vela(i, 100 + 5 * i, 102 + 5 * i) for i in range(4)]
    assert dibujos.tendencia(sube, "1H", PARAMETROS)["direccion"] == "alcista"
    assert dibujos.tendencia(reflejo(sube), "1H", PARAMETROS)["direccion"] == "bajista"
    assert dibujos.tendencia(VELAS[:4], "1H", PARAMETROS)["direccion"] == "lateral"
    assert dibujos.tendencia(sube[:3], "1H", PARAMETROS) == {"temporalidad": "1H", "direccion": None, "fuerza": None}


def test_las_zonas_llevan_el_margen_con_el_que_se_juntan_los_giros():
    zonas = [d for d in dibujos.dibujar(VELAS, PARAMETROS) if d["tipo"] == "zona"]
    assert zonas and all(z["margen"] == PARAMETROS["tolerancia_iguales"] * 2 for z in zonas)


def test_las_lineas_salen_del_extremo_y_el_tramo_es_el_mayor():
    velas = [vela(i, *v) for i, v in enumerate(
        [(10, 12), (15, 20), (11, 14), (13, 18), (8, 10), (30, 40), (25, 27), (28, 35), (26, 28)]
    )]
    por_tipo = {(e["tipo"], e.get("lado") or e.get("sentido")): e for e in dibujos.estructuras(velas, PARAMETROS)}
    maximos = por_tipo["tendencia", "arriba"]["puntos"]
    assert [p["precio"] for p in maximos] == [40, 35] and maximos[0]["hora"] == 5 * 60
    assert [p["precio"] for p in por_tipo["tendencia", "abajo"]["puntos"]] == [8, 25]
    assert [p["precio"] for p in por_tipo["tramo", "subida"]["puntos"]] == [8, 40]
    assert dibujos.estructuras(velas[:2], PARAMETROS)[0]["tipo"] == "tramo"
    assert dibujos.estructuras([], PARAMETROS) == []


def linea_de_maximos(altos, giro=1):
    velas = [vela(i, alto - 5, alto) for i, alto in enumerate(altos)]
    lineas = dibujos.estructuras(velas, {**PARAMETROS, "giro_lineas": giro})
    return next([p["precio"] for p in e["puntos"]] for e in lineas if e.get("lado") == "arriba")


def test_la_linea_sale_del_maximo_y_deja_los_giros_debajo():
    altos = [10, 30, 12, 15, 12, 20, 12, 14, 12]  # Del 30 al 20 la línea pasa por encima del 14; al 14, no del 20.
    assert linea_de_maximos(altos) == [30, 20]


def test_sin_giro_tras_el_maximo_une_los_dos_ultimos_giros():
    assert linea_de_maximos([10, 15, 10, 18, 10, 25, 40]) == [15, 18]


def test_las_lineas_saltan_los_giros_pequenos():
    altos = [10, 30, 12, 11, 10, 11, 20, 11, 10, 9, 8, 14, 8, 7]  # El 14 solo es giro de cerca, y el más tendido.
    assert linea_de_maximos(altos) == [30, 14]
    assert linea_de_maximos(altos, 4) == [30, 20]
