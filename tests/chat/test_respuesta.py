"""Pruebas de la validación de lo que contesta el modelo: solo cuenta lo que Nexa calculó."""

import json

from nexa.chat import contexto, respuesta

ANALISIS = {
    "dibujos": [
        {"tipo": "zona", "lado": "abajo", "desde": 10, "precio": 99.5, "toques": 2},
        {"tipo": "zona", "lado": "abajo", "desde": 20, "precio": 98.0, "toques": 1},
        {"tipo": "barrida", "lado": "arriba", "hora": 30, "precio": 103.2, "nivel": 103.0, "toques": 3},
        {"tipo": "barrida", "lado": "arriba", "hora": 40, "precio": 104.2, "nivel": 104.0, "toques": 2},
    ],
    "tendencia": [{"temporalidad": "1H", "direccion": "alcista", "fuerza": 0.4}],
}
ULTIMO = {"time": 50, "open": 100, "high": 101, "low": 99, "close": 100.123456}
NIVELES = contexto.niveles(ANALISIS, {"entrada": 100.0, "stop": 99.0}, ULTIMO, 2)


def interpretar(contenido):
    texto = contenido if isinstance(contenido, str) else json.dumps(contenido)
    return respuesta.interpretar(texto, NIVELES, 2)


def test_los_niveles_llevan_ids_estables_con_lo_mas_cercano_o_reciente_primero():
    assert NIVELES["zona_abajo_1"]["precio"] == 99.5 and NIVELES["zona_abajo_2"]["precio"] == 98.0
    assert NIVELES["barrida_arriba_1"]["hora"] == 40 and NIVELES["barrida_arriba_2"]["precio"] == 103.0
    assert NIVELES["barrida_arriba_1"]["extremo"] == 104.2
    assert NIVELES["precio_actual"]["precio"] == 100.12 and set(NIVELES) >= {"entrada", "stop"}
    assert "objetivo" not in NIVELES


def test_descarta_los_dibujos_inventados_pero_conserva_los_pasos():
    paso = interpretar({"pasos": [{"texto": "Mira.", "dibujos": [
        {"tipo": "linea", "nivel": "zona_abajo_1"},
        {"tipo": "linea", "nivel": "zona_abajo_7"},
        {"tipo": "linea", "nivel": 3},
        {"tipo": "linea", "precio": 55.5},
        {"tipo": "linea", "precio": True},
        {"tipo": "circulo", "nivel": "zona_abajo_1"},
        {"nivel": "zona_abajo_1"},
        "texto suelto",
    ]}]})["pasos"][0]
    assert [d["nivel"] for d in paso["dibujos"]] == ["zona_abajo_1"] and paso["texto"] == "Mira."


def test_un_precio_que_coincide_con_un_nivel_vale_y_uno_que_no_coincide_no():
    dibujos = interpretar({"pasos": [{"texto": "a", "dibujos": [
        {"tipo": "texto", "precio": 98.0, "etiqueta": "Abajo"}, {"tipo": "texto", "precio": 98.01}]}]})["pasos"][0]["dibujos"]
    assert [(d["nivel"], d["etiqueta"]) for d in dibujos] == [("zona_abajo_2", "Abajo")]


def test_los_dibujos_salen_resueltos_con_hora_lado_y_etiqueta_por_defecto():
    dibujos = interpretar({"pasos": [{"texto": "a", "dibujos": [
        {"tipo": "flecha", "nivel": "barrida_arriba_1"}, {"tipo": "linea", "nivel": "stop"},
        {"tipo": "linea", "nivel": "precio_actual", "etiqueta": "  \x00Aquí\x07  "}]}]})["pasos"][0]["dibujos"]
    assert dibujos[0] == {"tipo": "flecha", "nivel": "barrida_arriba_1", "precio": 104.0, "hora": 40, "lado": "arriba",
                          "etiqueta": "Barrida"}
    assert (dibujos[1]["hora"], dibujos[1]["lado"], dibujos[1]["etiqueta"]) == (50, "abajo", "Stop")
    assert dibujos[2]["etiqueta"] == "Aquí"


def test_pone_limites_a_los_pasos_a_los_dibujos_y_a_los_textos():
    muchos = {"pasos": [{"texto": f"Paso {n}", "dibujos": [{"tipo": "linea", "nivel": "stop"}] * 9} for n in range(9)]}
    pasos = interpretar(muchos)["pasos"]
    assert len(pasos) == respuesta.MAXIMO_PASOS and all(len(p["dibujos"]) == respuesta.MAXIMO_DIBUJOS for p in pasos)
    largo = interpretar({"pasos": [{"texto": "x" * 5000, "dibujos": [
        {"tipo": "linea", "nivel": "stop", "etiqueta": "y" * 100}]}]})["pasos"][0]
    assert len(largo["texto"]) == respuesta.MAXIMO_TEXTO and len(largo["dibujos"][0]["etiqueta"]) == respuesta.MAXIMO_ETIQUETA


def test_un_texto_largo_se_reparte_en_pasos_sin_cortar_nada():
    frases = [f"La frase {n} habla de EE. UU. y del precio 49.945,69 sin acabarse antes." for n in range(20)]
    texto = " ".join(frases)
    resultado = interpretar({"pasos": [{"texto": texto, "dibujos": [{"tipo": "linea", "nivel": "stop"}]}]})
    pasos = resultado["pasos"]
    assert len(pasos) > 1 and " ".join(p["texto"] for p in pasos) == texto
    assert all(len(p["texto"]) <= respuesta.MAXIMO_TEXTO and p["texto"].endswith("antes.") for p in pasos)
    assert all(p["dibujos"] == pasos[0]["dibujos"] for p in pasos)
    suelto = interpretar(texto)  # Sin JSON también llega entero.
    assert suelto["formato"] == "texto" and " ".join(p["texto"] for p in suelto["pasos"]) == texto


def test_salta_los_pasos_sin_texto_y_ignora_lo_que_rodea_al_json():
    resultado = interpretar('Claro:\n{"pasos": [{"texto": ""}, 5, {"texto": "Vale."}]}\nEspero que sirva.')
    assert resultado["formato"] == "json" and [p["texto"] for p in resultado["pasos"]] == ["Vale."]


def test_el_texto_nunca_se_interpreta_como_html():
    texto = '<img src=x onerror="alert(1)">'
    assert interpretar({"pasos": [{"texto": texto}]})["pasos"][0]["texto"] == texto  # Se pinta como texto en la app.
    assert interpretar("")["pasos"][0]["texto"] == "No pude leer la respuesta del modelo."


ANALISIS_AMPLIO = {
    **ANALISIS,
    "dibujos": [{**d, "margen": 0.2} if d["tipo"] == "zona" else d for d in ANALISIS["dibujos"]],
    "estructuras": [
        {"tipo": "tendencia", "lado": "arriba", "puntos": [{"hora": 10, "precio": 105.0}, {"hora": 40, "precio": 104.0}]},
        {"tipo": "tramo", "sentido": "subida", "puntos": [{"hora": 5, "precio": 97.0}, {"hora": 35, "precio": 103.0}]},
    ],
}
SUYOS = ({"tipo": "zona", "puntos": [{"hora": 1, "precio": 96.0}, {"hora": 2, "precio": 95.0}]},
         {"tipo": "horizontal", "puntos": [{"hora": 1, "precio": 101.5}]})
AMPLIOS = contexto.niveles(ANALISIS_AMPLIO, {"entrada": 100.0, "stop": 99.0, "objetivo": 102.0}, ULTIMO, 2, SUYOS)


def dibujos_de(*pedidos, niveles=AMPLIOS, texto="Mira."):
    contestado = json.dumps({"pasos": [{"texto": texto, "dibujos": list(pedidos)}]})
    return respuesta.interpretar(contestado, niveles, 2)["pasos"][0]["dibujos"]


def test_cada_dibujo_nuevo_sale_con_los_precios_del_programa():
    zona, linea, velas, barrida, rango, riesgo = dibujos_de(
        {"tipo": "zona", "nivel": "zona_abajo_1"}, {"tipo": "tendencia", "nivel": "linea_maximos"},
        {"tipo": "velas", "nivel": "tramo_subida"}, {"tipo": "barrida", "nivel": "barrida_arriba_1"},
        {"tipo": "rango", "desde": "zona_abajo_1", "hasta": "barrida_arriba_1"}, {"tipo": "riesgo", "precio2": 1},
    )
    assert (zona["precio"], zona["precio2"]) == (99.5, 99.7)
    assert (linea["precio"], linea["hora"], linea["precio2"], linea["hora2"]) == (105.0, 10, 104.0, 40)
    assert (velas["hora"], velas["hora2"]) == (5, 35)
    assert (barrida["precio"], barrida["precio2"]) == (104.0, 104.2)
    assert (rango["precio"], rango["precio2"]) == (99.5, 104.0)
    assert (riesgo["precio"], riesgo["precio2"], riesgo["precio3"]) == (100.0, 99.0, 102.0)


def test_descarta_lo_que_el_nivel_no_permite_o_no_existe():
    assert dibujos_de(
        {"tipo": "tendencia", "nivel": "zona_abajo_1"}, {"tipo": "linea", "nivel": "linea_maximos"},
        {"tipo": "zona", "nivel": "stop"}, {"tipo": "velas", "nivel": "zona_abajo_1"},
        {"tipo": "tendencia", "nivel": "linea_minimos"}, {"tipo": "velas", "nivel": "vela_3"},
        {"tipo": "rango", "desde": "zona_abajo_1", "hasta": "zona_abajo_1"},
    ) == []
    sin_operacion = contexto.niveles(ANALISIS, None, ULTIMO, 2)
    assert dibujos_de({"tipo": "riesgo"}, niveles=sin_operacion) == []


def test_los_dibujos_del_trader_se_pueden_citar():
    assert (AMPLIOS["tuyo_1"]["precio"], AMPLIOS["tuyo_1"]["hasta"]) == (95.0, 96.0)
    zona, linea = dibujos_de({"tipo": "zona", "nivel": "tuyo_1"}, {"tipo": "linea", "nivel": "tuyo_2"})
    assert (zona["precio"], zona["precio2"], linea["precio"]) == (95.0, 96.0, 101.5)


def test_sin_dibujos_se_marcan_los_niveles_que_nombra_el_texto():
    hechos = dibujos_de(texto="La zona de 99,50 aguanta, el stop está en 99,00 y 12,34 no es nada.")
    assert [(d["tipo"], d["nivel"]) for d in hechos] == [("zona", "zona_abajo_1"), ("linea", "stop")]
    miles = contexto.niveles(
        {"dibujos": [{"tipo": "zona", "lado": "abajo", "desde": 1, "precio": 46920.15, "toques": 1, "margen": 60}],
         "tendencia": []}, None, {**ULTIMO, "close": 47000.0}, 2)
    for escrito in ("En 46.920,15 hay una zona.", "En 46920.15 hay una zona."):
        assert dibujos_de(texto=escrito, niveles=miles)[0]["nivel"] == "zona_abajo_1", escrito


def test_los_ids_que_escriba_el_modelo_no_llegan_al_usuario():
    contestado = json.dumps({"pasos": [{"texto": "Mira zona_abajo_1 (99.50), zona_abajo_1, tuyo_1, linea_maximos y el stop."}]})
    texto = respuesta.interpretar(contestado, AMPLIOS, 2)["pasos"][0]["texto"]
    assert texto == "Mira 99.50, 99,50, tu dibujo, la línea de máximos y el stop."
    assert AMPLIOS["linea_maximos"]["direccion"] == "baja"


def test_fechas_y_enumeraciones_no_rompen_la_respuesta():
    assert dibujos_de(texto="El 22.12.2026, pasos 1,2,3 y la versión 1.2.3.") == []


def test_un_precio_con_tres_decimales_no_se_lee_como_millar():
    yenes = contexto.niveles(
        {"dibujos": [{"tipo": "zona", "lado": "abajo", "desde": 1, "precio": 150.25, "toques": 1, "margen": 0.1}],
         "tendencia": []}, None, {**ULTIMO, "close": 151.0}, 3)
    contestado = json.dumps({"pasos": [{"texto": "Zona en 150.250."}]})
    assert respuesta.interpretar(contestado, yenes, 3)["pasos"][0]["dibujos"][0]["nivel"] == "zona_abajo_1"


def test_la_zona_del_trader_lleva_sus_dos_bordes_y_donde_esta():
    suyos = ({"tipo": "zona", "puntos": [{"hora": 1, "precio": 130.0}, {"hora": 2, "precio": 120.0}]},)
    niveles = contexto.niveles(ANALISIS, None, {**ULTIMO, "close": 100.0}, 2, suyos)
    assert niveles["tuyo_1"]["posicion"] == "encima del precio actual" and niveles["tuyo_1"]["hasta"] == 130.0
    zona = dibujos_de({"tipo": "zona", "nivel": "tuyo_1"}, niveles=niveles)[0]
    assert (zona["precio"], zona["precio2"]) == (120.0, 130.0)


def test_no_se_repite_el_articulo_al_quitar_un_id():
    contestado = json.dumps({"pasos": [{"texto": "El precio_actual y la linea_maximos."}]})
    assert respuesta.interpretar(contestado, AMPLIOS, 2)["pasos"][0]["texto"] == "El precio actual y la línea de máximos."


def test_un_paso_sin_dibujos_ni_precios_se_senala_por_lo_que_nombra():
    def de(texto):
        return [(d["tipo"], d["nivel"]) for d in dibujos_de(texto=texto)]

    # La única línea de este caso baja: con «alcista» no se pinta, va el tramo de subida.
    assert de("La tendencia de 15 minutos es alcista.") == [("velas", "tramo_subida")]
    assert de("La tendencia es bajista.") == [("tendencia", "linea_maximos")]
    assert de("Los máximos caen.") == [("tendencia", "linea_maximos")]
    assert de("La zona de abajo aguanta.") == [("zona", "zona_abajo_1")]
    assert de("Ahí hubo una barrida.") == [("barrida", "barrida_arriba_1")]
    assert de("Faltan datos para decir más.") == []


def test_el_articulo_concuerda_al_quitar_un_id():
    contestado = json.dumps({"pasos": [{"texto": "Mira el tramo_subida, después del tramo_subida y junto al precio_actual."}]})
    texto = respuesta.interpretar(contestado, AMPLIOS, 2)["pasos"][0]["texto"]
    assert texto == "Mira la subida, después de la subida y junto al precio actual."


def test_una_nota_suelta_no_basta_para_un_paso_sobre_la_tendencia():
    hechos = dibujos_de({"tipo": "texto", "nivel": "precio_actual"}, texto="La tendencia de 15 minutos es bajista.")
    assert [d["tipo"] for d in hechos] == ["tendencia", "texto"]


def test_un_precio_de_la_pregunta_que_es_de_una_vela_se_puede_senalar():
    velas = [{"time": 10, "open": 45000.0, "high": 45100.0, "low": 44900.0, "close": 45019.85},
             {"time": 20, "open": 45019.85, "high": 45200.0, "low": 45010.0, "close": 45150.0}]
    analisis = {"dibujos": [], "tendencia": []}
    texto, citables = contexto.datos(
        "BTCUSD", "15m", 2, velas[-1], analisis, None, None,
        pregunta="¿No sube desde 45 019,85? ¿Y desde 12 345,00?", velas=velas,
    )
    assert citables["dicho_1"] == {"tipo": "precio", "precio": 45019.85, "hora": 20}
    assert "dicho_2" not in citables and '"dicho_1"' in texto  # El que no es de ninguna vela no se ofrece.
    contestado = json.dumps({"pasos": [{"texto": "Desde 45 019,85 subió."}]})
    paso = respuesta.interpretar(contestado, citables, 2)["pasos"][0]
    assert paso["texto"] == "Desde 45 019,85 subió."
    assert [(d["tipo"], d["precio"], d["hora"]) for d in paso["dibujos"]] == [("linea", 45019.85, 20)]


def test_una_etiqueta_no_puede_pintar_un_precio_inventado_ni_un_id():
    dibujos = interpretar({"pasos": [{"texto": "Mira.", "dibujos": [
        {"tipo": "linea", "nivel": "stop", "etiqueta": mala} for mala in ("Resistencia 123.45", "zona_abajo_1", "Sube 80%")
    ]}]})["pasos"][0]["dibujos"]
    assert [d["etiqueta"] for d in dibujos] == ["Stop"] * 3
    buenas = interpretar({"pasos": [{"texto": "Mira.", "dibujos": [
        {"tipo": "linea", "nivel": "stop", "etiqueta": "Máximo de 1H"},
        {"tipo": "texto", "precio": 98.0, "etiqueta": "Abajo, en 98"},
    ]}]})["pasos"][0]["dibujos"]
    assert [d["etiqueta"] for d in buenas] == ["Máximo de 1H", "Abajo, en 98"]


def test_un_precio_enorme_del_modelo_no_rompe_la_respuesta():
    paso = interpretar({"pasos": [{"texto": "Mira.", "dibujos": [{"tipo": "linea", "precio": 10**400}]}]})["pasos"][0]
    assert paso["dibujos"] == []
