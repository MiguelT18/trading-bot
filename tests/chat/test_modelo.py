"""Pruebas de la conexión con OpenRouter: todo simulado, sin gastar cupo ni red."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
import yaml

from nexa.chat import modelo
from nexa.chat.modelo import Ajustes, Chat, Cupo, ErrorChat

CLAVE = "sk-or-secreta-0123456789"
CONFIG = yaml.safe_load(Path("config.yaml").read_text(encoding="utf-8"))
PRINCIPAL, RESERVA = CONFIG["chat"]["modelo"], CONFIG["chat"]["reservas"][0]
DIA = 1_800_000_000.0


def cuerpo(texto="Hola", nombre=PRINCIPAL):
    return json.dumps({"model": nombre, "choices": [{"message": {"content": texto}}]}).encode()


class Servidor:
    """Un OpenRouter de mentira: apunta lo que recibe y contesta lo que se le diga."""

    def __init__(self, *respuestas):
        self.respuestas, self.recibido = list(respuestas), []

    def __call__(self, url, cabeceras, datos, espera):
        self.recibido.append((url, cabeceras, json.loads(datos), espera))
        respuesta = self.respuestas.pop(0) if len(self.respuestas) > 1 else self.respuestas[0]
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta


def crear(tmp_path, servidor, clave=CLAVE, reloj=lambda: DIA, **cambios):
    ajustes = Ajustes.de({"chat": {**CONFIG["chat"], **cambios}})
    cupo = Cupo(tmp_path / "chat" / "cupo.json", ajustes.limite_minuto, ajustes.limite_dia, reloj)
    return Chat(ajustes, lambda: clave, cupo, servidor)


def preguntar(chat):
    return chat.preguntar([{"role": "user", "content": "¿Qué ves?"}])


def preguntar_con(chat, elegido):
    return chat.preguntar([{"role": "user", "content": "hola"}], elegido)


def test_envia_una_peticion_con_la_lista_de_modelos_y_la_clave(tmp_path):
    servidor = Servidor((200, cuerpo("Todo en calma.")))
    respuesta = preguntar(crear(tmp_path, servidor))
    (url, cabeceras, datos, espera), = servidor.recibido
    assert url == "https://openrouter.ai/api/v1/chat/completions"
    assert cabeceras["Authorization"] == f"Bearer {CLAVE}"
    assert datos["models"] == [PRINCIPAL, RESERVA] and datos["max_tokens"] == CONFIG["chat"]["max_tokens"]
    assert datos["messages"] == [{"role": "user", "content": "¿Qué ves?"}] and espera == CONFIG["chat"]["espera_s"]
    assert (respuesta.texto, respuesta.modelo, respuesta.de_reserva) == ("Todo en calma.", PRINCIPAL, False)


def test_guarda_que_modelo_contesto_y_lo_marca_si_fue_la_reserva(tmp_path):
    chat = crear(tmp_path, Servidor((200, cuerpo(nombre=RESERVA))))
    respuesta = preguntar(chat)
    assert (respuesta.modelo, respuesta.de_reserva) == (RESERVA, True)
    assert chat.cupo.ultimo_modelo() == RESERVA
    # Con o sin «:free» al final, el principal sigue siendo el principal.
    assert not preguntar(crear(tmp_path, Servidor((200, cuerpo(nombre=PRINCIPAL.removesuffix(":free")))))).de_reserva


def test_un_modelo_elegido_va_primero_y_uno_ajeno_se_rechaza_sin_gastar_cupo(tmp_path):
    servidor = Servidor((200, cuerpo(nombre=RESERVA)))
    chat = crear(tmp_path, servidor)
    assert chat.lista() == [PRINCIPAL, RESERVA] and chat.lista(RESERVA) == [RESERVA, PRINCIPAL]
    assert preguntar_con(chat, RESERVA).modelo == RESERVA and servidor.recibido[0][2]["models"] == [RESERVA, PRINCIPAL]
    for ajeno in ("openai/gpt-5", "meta/otro:free", ""):
        with pytest.raises(ValueError, match="permitidos"):
            preguntar_con(chat, ajeno)
    assert len(servidor.recibido) == 1 and json.loads((tmp_path / "chat" / "cupo.json").read_text())["n"] == 1


def test_sin_clave_no_envia_ni_gasta_cupo(tmp_path):
    servidor = Servidor((200, cuerpo()))
    for vacia in (None, ""):
        with pytest.raises(ErrorChat) as error:
            preguntar(crear(tmp_path, servidor, clave=vacia))
        assert error.value.codigo == "sin_clave" and "OPENROUTER_API_KEY" in str(error.value)
    assert servidor.recibido == [] and not (tmp_path / "chat" / "cupo.json").exists()


def test_el_cupo_por_minuto_se_agota_y_se_renueva(tmp_path):
    ahora = [DIA]
    servidor = Servidor((200, cuerpo()))
    chat = crear(tmp_path, servidor, reloj=lambda: ahora[0])
    for _ in range(20):
        preguntar(chat)
    with pytest.raises(ErrorChat) as error:
        preguntar(chat)
    assert error.value.codigo == "cupo_minuto" and len(servidor.recibido) == 20
    ahora[0] += 61
    preguntar(chat)
    assert len(servidor.recibido) == 21


def test_el_cupo_del_dia_se_agota_se_recuerda_tras_reiniciar_y_se_renueva_a_medianoche_utc(tmp_path):
    ahora = [DIA]
    servidor = Servidor((200, cuerpo()))
    chat = crear(tmp_path, servidor, reloj=lambda: ahora[0], limite_minuto=1000)
    for _ in range(50):
        preguntar(chat)
        ahora[0] += 61
    reiniciado = crear(tmp_path, servidor, reloj=lambda: ahora[0], limite_minuto=1000)  # Otro proceso.
    with pytest.raises(ErrorChat) as error:
        preguntar(reiniciado)
    assert error.value.codigo == "cupo_dia" and len(servidor.recibido) == 50
    ahora[0] = DIA - DIA % 86400 + 86400 + 5  # Pasada la medianoche UTC.
    preguntar(reiniciado)
    assert len(servidor.recibido) == 51


@pytest.mark.parametrize("fallo", [OSError("sin red"), TimeoutError(), (503, b"{}"), (200, b"no es json"),
                                   (200, cuerpo("  ")), (200, b'{"error": {"code": 502}}'), (200, b'{"model": "x"}')])
def test_las_peticiones_fallidas_gastan_cupo_y_no_se_reintentan(tmp_path, fallo):
    servidor = Servidor(fallo)
    chat = crear(tmp_path, servidor)
    with pytest.raises(ErrorChat) as error:
        preguntar(chat)
    assert error.value.codigo == ("sin_conexion" if isinstance(fallo, OSError) else "caidos")
    assert len(servidor.recibido) == 1
    assert json.loads((tmp_path / "chat" / "cupo.json").read_text())["n"] == 1


@pytest.mark.parametrize("estado, codigo", [(401, "clave_rechazada"), (403, "clave_rechazada"), (429, "cupo_remoto"),
                                            (402, "pago"), (404, "caidos"), (500, "caidos")])
def test_cada_fallo_tiene_su_mensaje(tmp_path, estado, codigo):
    with pytest.raises(ErrorChat) as error:
        preguntar(crear(tmp_path, Servidor((estado, b'{"error": {"message": "detalle del servidor"}}'))))
    assert error.value.codigo == codigo and "detalle del servidor" not in str(error.value)


SATURADOS = json.dumps({"error": {"code": 429, "metadata": {"limit_source": "upstream_provider_shared_pool"}}}).encode()


@pytest.mark.parametrize("respuesta", [(429, SATURADOS), (200, SATURADOS)])
def test_un_429_de_los_proveedores_gratuitos_no_es_tu_cupo(tmp_path, respuesta):
    with pytest.raises(ErrorChat) as error:
        preguntar(crear(tmp_path, Servidor(respuesta)))
    assert error.value.codigo == "caidos" and "saturados" in str(error.value)


def test_los_mensajes_son_distintos_y_la_clave_nunca_sale(tmp_path):
    assert len(set(modelo.MENSAJES.values())) == len(modelo.MENSAJES)
    for fallo in (OSError(CLAVE), (401, CLAVE.encode()), (500, CLAVE.encode())):
        with pytest.raises(ErrorChat) as error:
            preguntar(crear(tmp_path, Servidor(fallo)))
        assert CLAVE not in str(error.value) and error.value.__cause__ is None


@pytest.mark.parametrize("cambio, queja", [
    ({"modelo": "google/gemma-4-31b-it"}, "gratuito"),
    ({"reservas": ["z-ai/glm-5.3:free", "openai/gpt-5"]}, "gratuito"),
    ({"reservas": [PRINCIPAL]}, "repetido"),
    ({"reservas": ["a/b:free", "c/d:free", "e/f:free"]}, "como mucho"),
    ({"modelo": ""}, "gratuito"),
    ({"reservas": ["a/b:free:extra"]}, "gratuito"),
    ({"max_tokens": 0}, "max_tokens"),
    ({"limite_dia": "50"}, "limite_dia"),
])
def test_rechaza_modelos_de_pago_y_ajustes_mal_escritos(cambio, queja):
    with pytest.raises(ValueError, match=queja):
        Ajustes.de({"chat": {**CONFIG["chat"], **cambio}})


def test_la_configuracion_de_verdad_es_valida_y_solo_tiene_modelos_gratuitos():
    ajustes = Ajustes.de(CONFIG)
    assert ajustes.modelos[0] == "google/gemma-4-31b-it:free" and all(m.endswith(":free") for m in ajustes.modelos)
    with pytest.raises(ValueError):
        Ajustes.de({})


def test_un_cupo_estropeado_empieza_de_cero(tmp_path):
    archivo = tmp_path / "chat" / "cupo.json"
    archivo.parent.mkdir()
    archivo.write_text("{roto", encoding="utf-8")
    preguntar(crear(tmp_path, Servidor((200, cuerpo()))))
    assert json.loads(archivo.read_text())["n"] == 1


def test_la_conexion_de_verdad_no_sigue_redirecciones():
    visitas = []

    class Manejador(BaseHTTPRequestHandler):
        def do_POST(self):
            self.rfile.read(int(self.headers.get("Content-Length", 0)))
            visitas.append(self.path)
            self.send_response(302 if self.path == "/chat" else 200)
            self.send_header("Location", "/otro")
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *a):
            pass

    servidor = HTTPServer(("127.0.0.1", 0), Manejador)
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        estado, _ = modelo.enviar(f"http://127.0.0.1:{servidor.server_port}/chat", {"Authorization": "x"}, b"{}", 5)
    finally:
        servidor.shutdown()
        servidor.server_close()
    assert estado == 302 and visitas == ["/chat"]
