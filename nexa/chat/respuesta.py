"""Lo que contesta el modelo, validado: pasos con texto y dibujos que citan niveles que Nexa calculó (E7.4, E7.3-d)."""

import json
import re

from nexa.chat.cifras import CIFRA, MILES, nombrados
from nexa.chat.contexto import ETIQUETAS

TIPOS = ("linea", "zona", "tendencia", "flecha", "velas", "barrida", "rango", "riesgo", "texto")
MAXIMO_PASOS = 8  # Del modelo; se le piden 5, y lo que sobre de ahí no se pierde.
MAXIMO_DIBUJOS = 6  # Por paso.
MAXIMO_TEXTO = 500  # Lo que pase de aquí sigue en otro paso: nunca se corta.
MAXIMO_ETIQUETA = 30
FIN_DE_FRASE = re.compile(r"(?<!EE\.)(?<=[.!?:;])\s+")
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
VALLA = re.compile(r"^\s*```[a-zA-Z]*\s*|\s*```\s*$")
TEMPORALIDAD = re.compile(r"\b(?:1|5|15|30)[mM]\b|\b[14][hHdD]\b")  # «Máximo de 1H» no es un precio.


def _limpio(valor) -> str:
    return CONTROL.sub("", valor).strip() if isinstance(valor, str) else ""


def _partir(texto: str) -> list[str]:
    """El texto entero en trozos que caben en un paso, separados por frases; si una no cabe, por palabras."""
    trozos = []
    while len(texto) > MAXIMO_TEXTO:
        ventana = texto[: MAXIMO_TEXTO + 1]
        cortes = [m.start() for m in FIN_DE_FRASE.finditer(ventana)]
        corte = cortes[-1] if cortes else ventana.rfind(" ")
        corte = corte if corte > 0 else MAXIMO_TEXTO
        trozos.append(texto[:corte].rstrip())
        texto = texto[corte:].lstrip()
    return [*trozos, texto]


def _objeto(texto: str):
    quitada = VALLA.sub("", texto.strip())
    for candidato in (quitada, quitada[quitada.find("{") : quitada.rfind("}") + 1]):
        try:
            return json.loads(candidato)
        except ValueError:
            continue
    return None


def _citado(crudo: dict, clave: str, citables: dict[str, dict], decimales: int) -> tuple[str, dict] | None:
    """El nivel que nombra `clave`: por su id, o por un precio que coincide con uno."""
    id_ = crudo.get(clave)
    if isinstance(id_, str) and id_ in citables:
        return id_, citables[id_]
    precio = crudo.get("precio")
    # El tope va antes de float(), que falla con enteros enormes.
    if clave == "nivel" and isinstance(precio, int | float) and not isinstance(precio, bool) and abs(precio) < 1e15:
        por_precio = {round(n["precio"], decimales): k for k, n in reversed(citables.items()) if "puntos" not in n}
        if id_ := por_precio.get(round(float(precio), decimales)):
            return id_, citables[id_]
    return None


def _trazado(tipo: str, crudo: dict, citables: dict[str, dict], decimales: int) -> tuple[str, dict, dict] | None:
    """El id, el nivel y lo que hace falta además para pintar `tipo`; nada si ese nivel no lo permite."""
    if tipo == "riesgo":
        if "entrada" not in citables or "stop" not in citables:
            return None
        mas = {"precio2": citables["stop"]["precio"]}
        if "objetivo" in citables:
            mas["precio3"] = citables["objetivo"]["precio"]
        return "entrada", citables["entrada"], mas
    if tipo == "rango":
        desde, hasta = (_citado(crudo, c, citables, decimales) for c in ("desde", "hasta"))
        if not desde or not hasta or "puntos" in desde[1] or "puntos" in hasta[1] or desde[0] == hasta[0]:
            return None
        return desde[0], desde[1], {"precio2": hasta[1]["precio"]}
    if not (citado := _citado(crudo, "nivel", citables, decimales)):
        return None
    id_, nivel = citado
    if tipo == "tendencia" or tipo == "velas" and nivel["tipo"] == "tramo":
        if nivel["tipo"] != ("tendencia" if tipo == "tendencia" else "tramo"):
            return None
        fin = nivel["puntos"][1]
        return id_, nivel, {"precio2": fin["precio"], "hora2": fin["hora"]}
    if "puntos" in nivel:  # Una línea inclinada o un tramo no son un precio.
        return None
    if tipo == "zona":
        if nivel["tipo"] != "zona" or not nivel.get("margen"):
            return None
        if "hasta" in nivel:  # La zona del trader tiene sus dos bordes puestos.
            return id_, nivel, {"precio2": nivel["hasta"]}
        hacia = 1 if nivel["lado"] == "abajo" else -1
        return id_, nivel, {"precio2": round(nivel["precio"] + hacia * nivel["margen"], decimales)}
    if tipo in ("velas", "barrida"):
        if nivel["tipo"] != "barrida":
            return None
        return id_, nivel, {"precio2": nivel.get("extremo", nivel["precio"]), "hora2": nivel["hora"]}
    return id_, nivel, {}


def _etiqueta(escrita, citables: dict[str, dict], decimales: int) -> str:
    """La etiqueta se pinta en el gráfico: nada si nombra un id o una cifra que no es un precio calculado."""
    texto = _limpio(escrita)
    if len(texto) > MAXIMO_ETIQUETA:  # En el gráfico no hay sitio para más.
        texto = texto[: MAXIMO_ETIQUETA - 1].rstrip() + "…"
    if "_" in texto:
        return ""
    calculados = {
        round(precio, decimales)
        for n in citables.values()
        for precio in (n.get("precio"), n.get("extremo"), n.get("hasta"), *(p["precio"] for p in n.get("puntos", ())))
        if precio is not None
    }
    for cifra in CIFRA.findall(MILES.sub("", TEMPORALIDAD.sub(" ", texto))):
        if not nombrados(cifra, decimales) & calculados:
            return ""
    return texto


def _dibujo(crudo, citables: dict[str, dict], decimales: int, ultimo: float) -> dict | None:
    """Un dibujo solo existe si cita niveles calculados: ningún precio ni vela sale del modelo."""
    if not isinstance(crudo, dict) or crudo.get("tipo") not in TIPOS:
        return None
    if not (trazado := _trazado(crudo["tipo"], crudo, citables, decimales)):
        return None
    id_, nivel, mas = trazado
    por_defecto = "Riesgo y beneficio" if crudo["tipo"] == "riesgo" else ETIQUETAS[nivel["tipo"]]
    etiqueta = _etiqueta(crudo.get("etiqueta"), citables, decimales) or por_defecto
    lado = nivel.get("lado") or ("abajo" if nivel["precio"] < ultimo else "arriba")
    return {"tipo": crudo["tipo"], "nivel": id_, "precio": nivel["precio"], "hora": nivel["hora"], "lado": lado,
            "etiqueta": etiqueta, **mas}


def _de_los_precios(texto: str, citables: dict[str, dict], decimales: int, ultimo: float) -> list[dict]:
    """Si el modelo no dibuja nada, se marcan los niveles cuyo precio nombra el texto."""
    quedan = nombrados(texto, decimales)
    encontrados = []
    for id_, nivel in citables.items():
        precio = round(nivel["precio"], decimales)
        if "puntos" in nivel or precio not in quedan:
            continue
        quedan.discard(precio)  # Un dibujo por precio, aunque lo compartan dos niveles.
        tipo = {"zona": "zona", "barrida": "barrida"}.get(nivel["tipo"], "linea")
        dibujo = _dibujo({"tipo": tipo, "nivel": id_}, citables, decimales, ultimo)
        encontrados.append(dibujo or _dibujo({"tipo": "linea", "nivel": id_}, citables, decimales, ultimo))
    return encontrados[:MAXIMO_DIBUJOS]


def _de_las_palabras(texto: str, citables: dict[str, dict], decimales: int, ultimo: float) -> list[dict]:
    """Si no hay dibujos ni precios, se señala lo que el texto nombra: tendencia, zonas, barridas u operación."""
    dice = lambda patron: re.search(patron, texto, re.IGNORECASE)
    pedidos = []
    lineas = [i for i in ("linea_minimos", "linea_maximos") if i in citables]
    if dice(r"tendencia|alcista|bajista|lateral|subiendo|bajando|máximos|mínimos"):
        if dice(r"máximos|mínimos"):
            elegidas = [i for i in lineas if dice("máximos" if i.endswith("maximos") else "mínimos")]
        elif dice(r"lateral"):
            elegidas = lineas
        else:  # Solo una línea que vaya en el sentido que dice el texto; si no hay, el tramo.
            sentido = "baja" if dice(r"bajista|bajando") else "sube"
            tramo = "tramo_bajada" if sentido == "baja" else "tramo_subida"
            elegidas = [i for i in lineas if citables[i].get("direccion") == sentido][:1] or [tramo]
        pedidos += [("velas" if i.startswith("tramo") else "tendencia", i) for i in elegidas]
    elif dice(r"subida|impulso"):
        pedidos.append(("velas", "tramo_subida"))
    elif dice(r"bajada|caída"):
        pedidos.append(("velas", "tramo_bajada"))
    if dice(r"\bzonas?\b|liquidez"):
        lados = [lado for lado in ("abajo", "arriba") if dice(rf"\b{lado}\b")] or ["abajo", "arriba"]
        pedidos += [("zona", f"zona_{lado}_1") for lado in lados]
    if dice(r"barrida|barrió|mecha"):
        pedidos.append(("barrida", next((i for i in citables if i.startswith("barrida_")), "")))
    if dice(r"operación|tu stop|tu objetivo"):
        pedidos.append(("riesgo", "entrada"))
    if not pedidos and dice(r"precio actual"):
        pedidos.append(("linea", "precio_actual"))
    hechos = [_dibujo({"tipo": t, "nivel": i}, citables, decimales, ultimo) for t, i in pedidos]
    return [d for d in hechos if d][:MAXIMO_DIBUJOS]


def _con_articulo(escrito: str, articulo: str, resto: str) -> str:
    antes = escrito.lower()
    if antes in ("del", "al"):
        junto = antes if articulo == "el" else f"{'de' if antes == 'del' else 'a'} la"
    else:
        junto = articulo
    return f"{junto[0].upper() if escrito[0].isupper() else junto[0]}{junto[1:]} {resto}"


def _sin_ids(texto: str, citables: dict[str, dict], decimales: int) -> str:
    """Los ids son para el programa: si el modelo los escribe, se cambian por el precio o por «tu dibujo»."""
    for id_, nivel in sorted(citables.items(), key=lambda par: -len(par[0])):
        if "_" not in id_:  # «entrada» y «stop» son palabras corrientes.
            continue
        if id_.startswith("tuyo_"):
            nombre = "tu dibujo"
        elif id_.startswith("linea_"):
            nombre = "la línea de " + id_.removeprefix("linea_").replace("maximos", "máximos").replace("minimos", "mínimos")
        elif id_.startswith("tramo_"):
            nombre = "la " + id_.removeprefix("tramo_")
        elif id_ == "precio_actual":
            nombre = "el precio actual"
        else:
            nombre = f"{nivel['precio']:,.{decimales}f}".translate(str.maketrans(",.", ".,"))
        # «zona_abajo_1 (46920.15)» se queda en el precio entre paréntesis.
        texto = re.sub(rf"\b{id_}\b\s*\(([\d.,]+)\)", r"\1", texto)
        if id_.startswith("tuyo_"):
            texto = re.sub(rf"\s*\({id_}\)", "", texto)  # «Tu zona (tuyo_1)» ya lo dice.
        # El artículo que traiga el texto se cambia por el del nombre: ni «el el precio» ni «del la subida».
        articulo, _, resto = nombre.partition(" ")
        if articulo in ("el", "la"):
            texto = re.sub(rf"\b(del|al|el|la) {id_}\b", lambda m, a=articulo, r=resto: _con_articulo(m[1], a, r),
                           texto, flags=re.IGNORECASE)
        texto = re.sub(rf"\b{id_}\b", nombre, texto)
    return texto


def interpretar(texto: str, citables: dict[str, dict], decimales: int) -> dict:
    """Pasos válidos si el JSON lo es; si no, solo el texto, sin dibujos."""
    ultimo = citables["precio_actual"]["precio"]
    objeto = _objeto(texto)
    pasos = []
    crudos = objeto.get("pasos") if isinstance(objeto, dict) else None
    for crudo in crudos[:MAXIMO_PASOS] if isinstance(crudos, list) else []:
        escrito = _limpio(crudo.get("texto")) if isinstance(crudo, dict) else ""
        if not escrito:
            continue
        dibujos = crudo.get("dibujos")
        validos = [_dibujo(d, citables, decimales, ultimo) for d in dibujos[:MAXIMO_DIBUJOS]] if isinstance(
            dibujos, list) else []
        hechos = [d for d in validos if d] or _de_los_precios(escrito, citables, decimales, ultimo)
        if all(d["tipo"] == "texto" for d in hechos):  # Una nota suelta no señala de qué habla el paso.
            hechos = (_de_las_palabras(escrito, citables, decimales, ultimo) + hechos)[:MAXIMO_DIBUJOS]
        # Los trozos de un paso largo comparten sus dibujos: siguen en pantalla mientras se lee.
        pasos += [{"texto": t, "dibujos": hechos} for t in _partir(_sin_ids(escrito, citables, decimales))]
    if pasos:
        return {"formato": "json", "pasos": pasos}
    escrito = _limpio(VALLA.sub("", texto)) or "No pude leer la respuesta del modelo."
    return {"formato": "texto", "pasos": [{"texto": t, "dibujos": []} for t in _partir(escrito)]}
