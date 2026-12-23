"""Pruebas del chat con sus tres proveedores: todo simulado, sin gastar cupo ni red."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

from nexa.chat import modelo
from nexa.chat.cupo import Cupo
from nexa.chat.modelo import Ajustes, Chat, ErrorChat

CONFIG = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
# Las pruebas fijan su propio orden: comprueban el cambio entre proveedores, no cuál va primero en config.yaml.
CONFIG["chat"]["proveedores"].sort(key=lambda p: ("gemini", "openrouter", "groq").index(p["nombre"]))
GEMINI, OPENROUTER, GROQ = (p["modelos"] for p in CONFIG["chat"]["proveedores"])
CLAVES = {"GEMINI_API_KEY": "secreta-gemini", "OPENROUTER_API_KEY": "secreta-or", "GROQ_API_KEY": "secreta-groq"}
DIA = 1_800_000_000.0


def bien(modelo_, texto="Hola", cabeceras=None):
    return 200, json.dumps({"model": modelo_, "choices": [{"message": {"content": texto}}]}).encode(), cabeceras or {}


def mal(estado, cuerpo=b"{}", cabeceras=None):
    return estado, cuerpo, cabeceras or {}


class Red:
    """Los tres proveedores de mentira: cada uno contesta lo suyo y se apunta lo que recibe."""

    def __init__(self, gemini=None, openrouter=None, groq=None):
        self.respuestas = {
            "generativelanguage": gemini or bien(GEMINI[0]),
            "openrouter": openrouter or bien(OPENROUTER[0]),
            "groq": groq or bien(GROQ[0]),
        }
        self.recibido = []

    def __call__(self, url, cabeceras, datos, espera):
        nombre = next(n for n in self.respuestas if n in url)
        self.recibido.append((nombre, url, cabeceras, json.loads(datos), espera))
        respuesta = self.respuestas[nombre]
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    @property
    def llamados(self):
        return [r[0] for r in self.recibido]


@pytest.fixture
def ahora():
    return [DIA]


@pytest.fixture
def crear(tmp_path, ahora):
    def crear(red, claves=CLAVES, ajustes=None, **extra):
        cupo = Cupo(tmp_path / "cupo.json", lambda: ahora[0])
        return Chat(ajustes or Ajustes.de(CONFIG), claves.get, cupo, red, **extra)

    return crear


def preguntar(chat, elegido=None):
    return chat.preguntar([{"role": "user", "content": "¿Qué ves?"}], elegido)


def test_responde_gemini_y_no_se_llama_a_nadie_mas(crear):
    red = Red()
    chat = crear(red)
    r = preguntar(chat)
    assert (r.proveedor, r.modelo, r.de_reserva, r.texto) == ("Gemini", GEMINI[0], False, "Hola")
    (_, url, cabeceras, datos, espera), = red.recibido
    assert url == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert cabeceras["Authorization"] == "Bearer secreta-gemini"
    assert datos["model"] == GEMINI[0] and datos["reasoning_effort"] == "low" and "models" not in datos
    assert datos["messages"] == [{"role": "user", "content": "¿Qué ves?"}] and espera == 22
    assert chat.cupo.ultimo() == {"proveedor": "gemini", "modelo": GEMINI[0]}


def test_falla_gemini_y_responde_openrouter(crear):
    red = Red(gemini=mal(503))
    r = preguntar(crear(red))
    assert (r.proveedor, r.modelo, r.de_reserva) == ("OpenRouter", OPENROUTER[0], True)
    assert red.llamados == ["generativelanguage", "openrouter"]
    assert red.recibido[1][3]["models"] == OPENROUTER and red.recibido[1][2]["Authorization"] == "Bearer secreta-or"


def test_fallan_los_dos_y_responde_groq(crear):
    red = Red(gemini=mal(500), openrouter=TimeoutError())
    r = preguntar(crear(red))
    assert (r.proveedor, r.modelo, r.de_reserva) == ("Groq", GROQ[0], True)
    _, url, cabeceras, datos, _ = red.recibido[-1]
    assert url == "https://api.groq.com/openai/v1/chat/completions" and cabeceras["User-Agent"] == "Nexa"
    assert datos["max_completion_tokens"] == 1500 and "max_tokens" not in datos and datos["include_reasoning"] is False


def test_fallan_los_tres_una_sola_vez_cada_uno(crear):
    red = Red(gemini=mal(503), openrouter=OSError("sin red"), groq=TimeoutError())
    with pytest.raises(ErrorChat) as error:
        preguntar(crear(red))
    assert error.value.codigo == "caidos" and len(red.recibido) == 3
    assert error.value.fallos == [("gemini", "caidos"), ("openrouter", "sin_conexion"), ("groq", "tiempo")]
    mensaje = str(error.value)
    assert "Gemini: no responde" in mensaje and "Groq: tardó demasiado" in mensaje and "sigue funcionando" in mensaje


@pytest.mark.parametrize("fallo", [TimeoutError(), mal(503)])
def test_quien_acaba_de_fallar_no_hace_esperar_otra_vez(crear, ahora, fallo):
    red = Red(gemini=fallo)
    chat = crear(red, reloj=lambda: ahora[0])
    preguntar(chat)
    r = preguntar(chat)
    assert red.llamados == ["generativelanguage", "openrouter", "openrouter"] and r.de_reserva
    ahora[0] += 301  # Pasada la pausa vuelve a ser el primero.
    preguntar(chat)
    assert red.llamados[3] == "generativelanguage"


def test_el_que_fallaba_sigue_en_la_cola_y_el_elegido_va_primero(crear):
    red = Red(gemini=mal(503), openrouter=mal(503), groq=mal(503))
    chat = crear(red)
    for elegido in (None, None, GEMINI[0]):
        with pytest.raises(ErrorChat):
            preguntar(chat, elegido)
    assert len(red.llamados) == 8 and red.llamados[6] == "generativelanguage"  # Groq: solo 2 por minuto.


@pytest.mark.parametrize("fallo, motivo", [
    (mal(429), "cupo_remoto"), (mal(500), "caidos"), (mal(502), "caidos"), (mal(404), "caidos"),
    (TimeoutError(), "tiempo"), (OSError("x"), "sin_conexion"), (ValueError("x"), "sin_conexion"),
    (mal(401), "clave_rechazada"), (mal(403), "clave_rechazada"), (mal(402), "pago"),
    (mal(400, b'[{"error": {"message": "API key not valid.", "status": "INVALID_ARGUMENT"}}]'), "clave_rechazada"),
    (mal(400), "caidos"), (mal(200, b"no es json"), "caidos"), (bien("x", "  "), "caidos"),
    (mal(200, b'{"error": {"code": 502}}'), "caidos"),
])
def test_cualquier_fallo_pasa_al_siguiente(crear, fallo, motivo):
    red = Red(gemini=fallo)
    assert preguntar(crear(red)).proveedor == "OpenRouter"
    with pytest.raises(ErrorChat) as error:
        preguntar(crear(Red(gemini=fallo, openrouter=mal(500), groq=mal(500)), ajustes=Ajustes.de(CONFIG)))
    assert error.value.fallos[0] == ("gemini", "pausa" if motivo == "cupo_remoto" else motivo)


def test_si_falta_una_clave_se_salta_sin_gastar_cupo(crear, tmp_path):
    red = Red()
    r = preguntar(crear(red, {k: v for k, v in CLAVES.items() if k != "GEMINI_API_KEY"}))
    assert r.proveedor == "OpenRouter" and red.llamados == ["openrouter"]
    assert "gemini" not in json.loads((tmp_path / "cupo.json").read_text())["proveedores"]


def test_con_el_cupo_de_uno_agotado_se_pasa_al_siguiente(crear, ahora):
    red = Red()
    chat = crear(red)
    for _ in range(20):  # El día de Gemini.
        assert preguntar(chat).proveedor == "Gemini"
        ahora[0] += 61
    assert preguntar(chat).proveedor == "OpenRouter" and red.llamados.count("generativelanguage") == 20


def test_las_fallidas_gastan_cupo(crear, ahora, tmp_path):
    chat = crear(Red(gemini=mal(500)))
    preguntar(chat)
    assert len(json.loads((tmp_path / "cupo.json").read_text())["proveedores"]["gemini"]["envios"]) == 1


@pytest.mark.parametrize("cabeceras, segundos", [
    ({}, 300), ({"Retry-After": "20"}, 20), ({"retry-after": "7.5"}, 7.5), ({"Retry-After": "pronto"}, 300),
    ({"Retry-After": "-1"}, 300), ({"Retry-After": "nan"}, 300), ({"Retry-After": "999999999"}, 86_400),
])
def test_tras_un_429_queda_en_pausa_lo_que_diga_retry_after(crear, ahora, cabeceras, segundos):
    red = Red(gemini=mal(429, cabeceras=cabeceras))
    chat = crear(red)
    preguntar(chat)
    ahora[0] += segundos - 1
    assert preguntar(chat).proveedor == "OpenRouter" and red.llamados.count("generativelanguage") == 1
    ahora[0] += 2
    preguntar(chat)
    assert red.llamados.count("generativelanguage") == 2


@pytest.mark.parametrize("estado", [429, 200])
def test_un_429_de_proveedores_saturados_no_es_tu_cupo_pero_pausa(crear, estado):
    saturado = json.dumps({"error": {"code": 429, "metadata": {"limit_source": "upstream_provider"}}}).encode()
    chat = crear(Red(gemini=mal(500), openrouter=mal(estado, saturado), groq=mal(500)))
    for motivo in ("caidos", "pausa"):
        with pytest.raises(ErrorChat) as error:
            preguntar(chat)
        assert error.value.fallos[1] == ("openrouter", motivo)


def test_hay_un_tiempo_maximo_para_toda_la_pregunta(crear):
    reloj = [0.0]
    red = Red(gemini=mal(500), openrouter=mal(500), groq=mal(500))

    def lenta(*argumentos):
        reloj[0] += 35
        return red(*argumentos)

    with pytest.raises(ErrorChat) as error:
        preguntar(crear(lenta, reloj=lambda: reloj[0]))
    assert [r[4] for r in red.recibido] == [22, 22]
    # Aunque un intento tarde más que su espera, la pregunta no pasa del total.
    assert error.value.fallos[2] == ("groq", "sin_tiempo")


def test_si_los_dos_primeros_agotan_su_espera_groq_aun_contesta(crear):
    reloj = [0.0]
    red = Red(gemini=TimeoutError(), openrouter=TimeoutError())

    def agota(url, cabeceras, datos, espera):
        if "groq" not in url:
            reloj[0] += espera
        return red(url, cabeceras, datos, espera)

    assert preguntar(crear(agota, reloj=lambda: reloj[0])).proveedor == "Groq"
    assert [r[4] for r in red.recibido] == [22, 22, 15]


def test_un_proveedor_que_no_acaba_se_corta(crear):
    soltar = threading.Event()
    config = {"chat": {**CONFIG["chat"], "proveedores": [
        {**CONFIG["chat"]["proveedores"][0], "espera_s": 0.05}, CONFIG["chat"]["proveedores"][2]]}}
    red = Red()

    def colgada(url, *resto):
        if "generativelanguage" in url:
            soltar.wait(5)
        return red(url, *resto)

    assert preguntar(crear(colgada, ajustes=Ajustes.de(config))).proveedor == "Groq"
    soltar.set()


def test_un_modelo_elegido_va_primero_y_uno_ajeno_se_rechaza(crear):
    red = Red(openrouter=bien(OPENROUTER[1]))
    chat = crear(red)
    r = preguntar(chat, OPENROUTER[1])
    assert (r.modelo, r.de_reserva) == (OPENROUTER[1], False)
    assert red.recibido[0][3]["models"] == [OPENROUTER[1], OPENROUTER[0]]
    assert [p.nombre for p, _ in chat.orden(GROQ[0])] == ["groq", "gemini", "openrouter"]
    for ajeno in ("openai/gpt-5", "meta/otro:free", "gemini-3.5-pro", ""):
        with pytest.raises(ValueError, match="permitidos"):
            preguntar(chat, ajeno)
    assert len(red.recibido) == 1


def test_la_reserva_de_openrouter_se_marca(crear):
    r = preguntar(crear(Red(openrouter=bien(OPENROUTER[1]))), OPENROUTER[0])
    assert r.de_reserva


def test_las_claves_nunca_salen_en_los_mensajes(crear, capsys):
    for fallo in (OSError(CLAVES["GEMINI_API_KEY"]), ValueError("Bearer secreta-gemini"),
                  mal(401, b"secreta-gemini"), mal(500, b"secreta-gemini")):
        with pytest.raises(ErrorChat) as error:
            preguntar(crear(Red(gemini=fallo, openrouter=fallo, groq=fallo)))
        assert "secreta" not in str(error.value) and error.value.__cause__ is None
    assert "secreta" not in "".join(capsys.readouterr())


def con(indice, **cambios):
    proveedores = [dict(p) for p in CONFIG["chat"]["proveedores"]]
    proveedores[indice].update(cambios)
    return {"chat": {**CONFIG["chat"], "proveedores": proveedores}}


@pytest.mark.parametrize("config, queja", [
    (con(0, modelos=["gemini-3.5-pro"]), "gratuitos"),
    (con(1, modelos=["openai/gpt-5"]), "gratuitos"),
    (con(1, modelos=["a/b:free:extra"]), "gratuitos"),
    (con(2, modelos=["llama-de-pago"]), "gratuitos"),
    (con(0, modelos=[]), "modelos"),
    (con(1, modelos=["a/b:free", "a/b:free"]), "repetido"),
    (con(1, modelos=["a/b:free", "c/d:free", "e/f:free", "g/h:free"]), "como mucho"),
    (con(0, nombre="otro"), "desconocido"),
    (con(0, nombre="groq", modelos=GROQ), "repetido"),
    (con(0, reinicio="Marte/Olimpo"), "reinicio"),
    (con(0, max_tokens=0), "max_tokens"),
    (con(2, limite_dia="50"), "limite_dia"),
    (con(0, razonamiento="mucho"), "razonamiento"),
    ({"chat": {**CONFIG["chat"], "tiempo_total_s": 0}}, "tiempo_total_s"),
    (con(0, espera_s=30), "suma"),
    ({}, "proveedores"),
])
def test_rechaza_modelos_fuera_de_la_lista_y_ajustes_mal_escritos(config, queja):
    with pytest.raises(ValueError, match=queja):
        Ajustes.de(config)


def test_la_configuracion_de_verdad_sigue_el_orden_pedido():
    ajustes = Ajustes.de(CONFIG)
    assert [p.nombre for p in ajustes.proveedores] == ["gemini", "openrouter", "groq"]
    assert [p.reinicio for p in ajustes.proveedores] == ["America/Los_Angeles", "UTC", "24h"]


def test_la_conexion_de_verdad_no_sigue_redirecciones():
    visitas = []

    class Manejador(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            visitas.append(self.path)
            self.send_response(302 if self.path == "/chat" else 200)
            self.send_header("Location", "/otro")
            self.send_header("Retry-After", "9")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *a):
            pass

    servidor = HTTPServer(("127.0.0.1", 0), Manejador)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        url = f"http://127.0.0.1:{servidor.server_port}/chat"
        estado, _, cabeceras = modelo.enviar(url, {"Authorization": "x"}, b"{}", 5)
    finally:
        servidor.shutdown()
        servidor.server_close()
    assert estado == 302 and visitas == ["/chat"] and cabeceras["Retry-After"] == "9"


def test_en_config_groq_va_primero():  # DEC-074
    config = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
    assert [p.nombre for p in Ajustes.de(config).proveedores] == ["groq", "gemini", "openrouter"]
