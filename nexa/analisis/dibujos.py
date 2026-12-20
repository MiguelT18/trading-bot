"""Lo que Zentora dibuja sobre el gráfico: tendencia, zonas de liquidez y barridas, como datos (E7.3)."""

from nexa.analisis.estructura import invertir
from nexa.analisis.liquidez import recorrer
from nexa.analisis.medidas import direccion, medir
from nexa.mercado.velas import Vela

TEMPORALIDADES_TENDENCIA = ("1H", "15m")  # DEC-024.
ZONAS_POR_LADO = 3  # Las más cercanas al precio: con más, el gráfico no se lee.
BARRIDAS = 10  # Las últimas.


def cerradas(velas: list[Vela]) -> list[Vela]:
    """Sin la última de Deriv, que está en formación: solo se sabe cerrada una vela si ya hay otra detrás.

    No depende del reloj del equipo ni de cuándo se pidieron las velas (la API las guarda unos segundos).
    Justo tras un cierre, antes de que llegue la vela nueva, se pierde una cerrada: se ve en el siguiente refresco.
    """
    return velas[:-1]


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


def _de_un_lado(velas: list[Vela], parametros: dict, lado: str) -> list[dict]:
    """Zonas y barridas bajo los mínimos («abajo») o sobre los máximos («arriba»)."""
    # La liquidez está escrita sobre mínimos: para los máximos se reflejan los precios.
    signo = 1 if lado == "abajo" else -1
    vistas = velas if lado == "abajo" else invertir(velas)
    estado, barridas = None, []
    # Con granularidad 0, el «momento» de cada estado es el de la propia vela.
    for estado in recorrer(vistas, 0, parametros):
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
            "hora": b.momento,  # La vela que la hizo.
            "precio": signo * b.extremo,
            "nivel": signo * b.nivel,
            "toques": b.toques,
        }
        for b in barridas[-BARRIDAS:]
    ]


def dibujar(velas: list[Vela], parametros: dict) -> list[dict]:
    """Recibe solo velas cerradas."""
    return _de_un_lado(velas, parametros, "abajo") + _de_un_lado(velas, parametros, "arriba")
