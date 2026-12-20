"""Lo que Zentora dibuja sobre el gráfico: tendencia, zonas de liquidez y barridas, como datos (E7.3)."""

from nexa.analisis.estructura import invertir
from nexa.analisis.liquidez import recorrer
from nexa.analisis.medidas import direccion, medir
from nexa.mercado.velas import Vela

TEMPORALIDADES_TENDENCIA = ("1H", "15m")  # DEC-024.
ZONAS_POR_LADO = 3  # Las más cercanas al precio: con más, el gráfico no se lee.
BARRIDAS = 10  # Las últimas.


def cerradas(velas: list[Vela], granularidad: int, ahora: float) -> list[Vela]:
    """Sin la vela en formación: un dibujo no puede cambiar antes de que cierre."""
    return [v for v in velas if v.epoch + granularidad <= ahora]


def tendencia(velas: list[Vela], temporalidad: str, parametros: dict) -> dict:
    """Fuerza de las últimas N velas cerradas; sin datos suficientes no se inventa una dirección."""
    ajustes = parametros["tendencia"][temporalidad]
    if len(velas) < ajustes["n"]:
        return {"temporalidad": temporalidad, "direccion": None, "fuerza": None}
    fuerza = medir(velas[-ajustes["n"] :]).fuerza
    return {
        "temporalidad": temporalidad,
        "direccion": direccion(fuerza, ajustes["umbral"]),
        "fuerza": round(fuerza, 2),
    }


def _de_un_lado(velas: list[Vela], granularidad: int, parametros: dict, lado: str) -> list[dict]:
    """Zonas y barridas bajo los mínimos («abajo») o sobre los máximos («arriba»)."""
    # La liquidez está escrita sobre mínimos: para los máximos se reflejan los precios.
    signo = 1 if lado == "abajo" else -1
    vistas = velas if lado == "abajo" else invertir(velas)
    estado, barridas = None, []
    for estado in recorrer(vistas, granularidad, parametros):
        if estado.barrida:
            barridas.append(estado.barrida)
    if estado is None:
        return []
    zonas = sorted(estado.zonas, key=lambda z: -z[0])[:ZONAS_POR_LADO]  # La más alta es la más cercana.
    return [
        {"tipo": "zona", "lado": lado, "desde": vistas[indice].epoch, "precio": signo * nivel, "toques": toques}
        for nivel, toques, indice, _ in zonas
    ] + [
        {
            "tipo": "barrida",
            "lado": lado,
            "hora": b.momento - granularidad,  # La vela que la hizo.
            "precio": signo * b.extremo,
            "nivel": signo * b.nivel,
            "toques": b.toques,
        }
        for b in barridas[-BARRIDAS:]
    ]


def dibujar(velas: list[Vela], granularidad: int, parametros: dict) -> list[dict]:
    """Recibe solo velas cerradas."""
    return _de_un_lado(velas, granularidad, parametros, "abajo") + _de_un_lado(
        velas, granularidad, parametros, "arriba"
    )
