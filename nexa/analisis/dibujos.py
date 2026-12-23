"""Lo que Zentora dibuja sobre el gráfico: tendencia, zonas de liquidez y barridas, como datos (E7.3)."""

from nexa.analisis.estructura import es_maximo_giro, es_minimo_giro, invertir
from nexa.analisis.liquidez import recorrer
from nexa.analisis.medidas import direccion, medir
from nexa.mercado.velas import Vela

TEMPORALIDADES_TENDENCIA = ("1H", "15m")  # DEC-024.
ZONAS_POR_LADO = 3  # Las más cercanas al precio: con más, el gráfico no se lee.
BARRIDAS = 10  # Las últimas.
VELAS_TRAMO = 96  # Donde se busca el mayor tramo y el extremo del que salen las líneas (un día en 15m).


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
    # El margen con el que se juntan los giros casi iguales: el ancho con el que se sombrea la zona.
    margen = parametros["tolerancia_iguales"] * (estado.rango or 0)
    return [
        {"tipo": "zona", "lado": lado, "desde": vistas[indice].epoch, "precio": signo * nivel, "toques": toques,
         "margen": margen}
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


def estructuras(velas: list[Vela], parametros: dict) -> list[dict]:
    """Lo que Nexa puede señalar además de zonas y barridas: las líneas de tendencia y el mayor tramo.

    Las líneas salen del máximo o mínimo reciente como se trazan a ojo: describen, no predicen. Recibe solo velas
    cerradas.
    """
    n = parametros["giro_lineas"]
    encontradas = []
    lados = (("arriba", es_maximo_giro, "high", max), ("abajo", es_minimo_giro, "low", min))
    for lado, es_giro, extremo, mas in lados:
        giros = [k for k in range(n, len(velas) - n) if es_giro(velas, k, n)]
        if par := _linea(velas, giros, extremo, mas):
            puntos = [{"hora": velas[k].epoch, "precio": getattr(velas[k], extremo)} for k in par]
            encontradas.append({"tipo": "tendencia", "lado": lado, "puntos": puntos})
    if tramo := _mayor_tramo(velas[-VELAS_TRAMO:]):
        encontradas.append(tramo)
    return encontradas


def _linea(velas: list[Vela], giros: list[int], extremo: str, mas) -> list[int] | None:
    """Las dos velas que une la línea: la del máximo (o mínimo) reciente y el giro posterior que deja a los demás
    giros de su mismo lado. Si el extremo es tan nuevo que no hay giro detrás, los dos últimos giros."""
    precio = lambda k: getattr(velas[k], extremo)
    if velas:
        ancla = mas(range(max(0, len(velas) - VELAS_TRAMO), len(velas)), key=precio)
        if despues := [k for k in giros if k > ancla]:
            return [ancla, mas(despues, key=lambda k: (precio(k) - precio(ancla)) / (k - ancla))]
    return giros[-2:] if len(giros) >= 2 else None


def _mayor_tramo(velas: list[Vela]) -> dict | None:
    """La mayor subida (de un mínimo a un máximo posterior) o bajada, la que más precio recorra."""
    mejor = None  # (recorrido, sentido, vela de salida, vela de llegada)
    for sentido, salida, llegada, signo in (("subida", "low", "high", 1), ("bajada", "high", "low", -1)):
        origen = None
        for v in velas:
            if origen is None or signo * getattr(v, salida) < signo * getattr(origen, salida):
                origen = v
            recorrido = signo * (getattr(v, llegada) - getattr(origen, salida))
            if v is not origen and recorrido > 0 and (mejor is None or recorrido > mejor[0]):
                mejor = (recorrido, sentido, {"hora": origen.epoch, "precio": getattr(origen, salida)},
                         {"hora": v.epoch, "precio": getattr(v, llegada)})
    if mejor is None:
        return None
    return {"tipo": "tramo", "sentido": mejor[1], "puntos": [mejor[2], mejor[3]]}
