"""Página HTML con el gráfico de velas de cada operación de ejemplo."""

import time
from html import escape

from zentora.mercado.velas import Vela, agrupar

ANCHO, ALTO = 960, 360
MARGEN_DERECHO, MARGEN_INFERIOR, MARGEN_SUPERIOR = 170, 26, 18
MAXIMO_VELAS = 140
TEMPORALIDADES = {60: "1 minuto", 300: "5 minutos", 900: "15 minutos", 1800: "30 minutos",
                  3600: "1 hora", 14400: "4 horas", 86400: "1 día"}

ESTILO = """
:root { --fondo:#fcfcfb; --texto:#0b0b0b; --suave:#52514e; --rejilla:#e6e5e0;
  --sube:#008300; --baja:#e34948; --zona:#4a3aa7; --entrada:#2a78d6; }
@media (prefers-color-scheme: dark) { :root { --fondo:#1a1a19; --texto:#ffffff;
  --suave:#c3c2b7; --rejilla:#383835; --sube:#0ca30c; --baja:#e66767; --zona:#9085e9;
  --entrada:#3987e5; } }
body { background:var(--fondo); color:var(--texto); font:15px/1.5 system-ui, sans-serif;
  max-width:980px; margin:0 auto; padding:16px; }
h2 { margin-top:48px; font-size:19px; } h3 { font-size:14px; color:var(--suave); margin-bottom:4px; }
svg { width:100%; height:auto; display:block; } svg text { fill:var(--suave); font-size:11px; }
.rejilla { stroke:var(--rejilla); stroke-width:1; }
.sube { stroke:var(--sube); fill:var(--fondo); } .baja { stroke:var(--baja); fill:var(--baja); }
.nivel { stroke-width:2; fill:none; } svg text.etiqueta { fill:var(--texto); }
.zona { stroke:var(--zona); stroke-dasharray:2 4; } .entrada { stroke:var(--entrada); }
.stop { stroke:var(--baja); stroke-dasharray:8 4; } .objetivo { stroke:var(--sube); stroke-dasharray:8 4; }
.momento { stroke:var(--suave); stroke-dasharray:3 3; }
.punto { fill:var(--entrada); stroke:var(--fondo); stroke-width:2; }
"""

AYUDA = """<p>Cada operación tiene dos gráficos: el de arriba muestra dónde estaba la zona de
liquidez y el de abajo, la entrada y la salida de cerca. Vela <b>hueca</b>: sube. Vela
<b>rellena</b>: baja. Las horas están en <b>UTC</b>. Pasa el ratón sobre una vela para ver sus
precios.</p>
<ul><li><b>Zona</b>: el mínimo (Boom) o máximo (Crash) anterior donde se acumula liquidez.</li>
<li><b>Barrida</b>: la vela que perfora la zona con la mecha y cierra de vuelta.</li>
<li><b>Orden llena</b> y <b>giro anterior</b> (entrada anticipada): cuándo se activa la orden
pendiente y el punto tras el que va el stop.</li>
<li><b>Entrada</b>, <b>stop loss</b> y <b>take profit</b>: los niveles de la operación.</li></ul>"""


def hora(epoch: int, formato: str = "%d/%m %H:%M") -> str:
    return time.strftime(formato, time.gmtime(epoch))


def ventana(velas: list[Vela], desde: int, hasta: int) -> list[Vela]:
    return [v for v in velas if desde <= v.epoch <= hasta]


def dibujar(
    velas: list[Vela],
    granularidad: int,
    niveles: list,
    momentos: list,
    puntos: list,
    alto: int = ALTO,
    margen_derecho: int = MARGEN_DERECHO,
) -> str:
    """SVG de velas. niveles: (precio, clase, nombre); momentos: (epoch, nombre);
    puntos: (epoch, precio, nombre)."""
    precios = [p for v in velas for p in (v.high, v.low)] + [n[0] for n in niveles]
    minimo, maximo = min(precios), max(precios)
    holgura = (maximo - minimo) * 0.06 or 1
    minimo, maximo = minimo - holgura, maximo + holgura
    ancho_util = ANCHO - margen_derecho
    alto_util = alto - MARGEN_INFERIOR - MARGEN_SUPERIOR
    paso = ancho_util / len(velas)

    def y(precio):
        return round(MARGEN_SUPERIOR + (maximo - precio) / (maximo - minimo) * alto_util, 1)

    def x(epoch):
        # Posición de la vela que contiene ese momento.
        indice = sum(v.epoch <= epoch for v in velas) - 1
        return round((max(indice, 0) + 0.5) * paso, 1)

    partes = [f'<svg viewBox="0 0 {ANCHO} {alto}" role="img">']
    for i in range(5):
        precio = minimo + (maximo - minimo) * (i + 0.5) / 5
        partes.append(
            f'<line class="rejilla" x1="0" x2="{ancho_util}" y1="{y(precio)}" y2="{y(precio)}"/>'
            f'<text x="2" y="{y(precio) - 3}">{precio:.1f}</text>'
        )
    for i in range(0, len(velas), max(1, len(velas) // 6)):
        partes.append(f'<text x="{round(i * paso, 1)}" y="{alto - 8}">{hora(velas[i].epoch)}</text>')
    # Antes que las velas, para no tapar las mechas.
    for epoch, nombre in momentos:
        partes.append(
            f'<line class="momento" x1="{x(epoch)}" x2="{x(epoch)}" y1="{MARGEN_SUPERIOR}" '
            f'y2="{alto - MARGEN_INFERIOR}"/><text x="{x(epoch) + 3}" y="12">{escape(nombre)}</text>'
        )
    cuerpo = max(paso * 0.65, 1)
    for i, v in enumerate(velas):
        centro = round((i + 0.5) * paso, 1)
        clase = "sube" if v.close >= v.open else "baja"
        arriba, abajo = y(max(v.open, v.close)), y(min(v.open, v.close))
        partes.append(
            f'<g class="{clase}"><title>{hora(v.epoch)}  apertura {v.open:.3f}  máximo '
            f"{v.high:.3f}  mínimo {v.low:.3f}  cierre {v.close:.3f}</title>"
            f'<line x1="{centro}" x2="{centro}" y1="{y(v.high)}" y2="{arriba}"/>'
            f'<line x1="{centro}" x2="{centro}" y1="{abajo}" y2="{y(v.low)}"/>'
            f'<rect x="{round(centro - cuerpo / 2, 1)}" y="{arriba}" width="{round(cuerpo, 1)}" '
            f'height="{max(round(abajo - arriba, 1), 1)}"/></g>'
        )
    # Las etiquetas de la derecha se separan para que no se pisen.
    anterior = -20.0
    for precio, clase, nombre in sorted(niveles, reverse=True):
        altura = y(precio)
        etiqueta = max(altura + 4, anterior + 14)
        anterior = etiqueta
        partes.append(
            f'<line class="nivel {clase}" x1="0" x2="{ancho_util}" y1="{altura}" y2="{altura}"/>'
            f'<line class="nivel {clase}" x1="{ancho_util + 4}" x2="{ancho_util + 22}" '
            f'y1="{etiqueta - 4}" y2="{etiqueta - 4}"/>'
            f'<text class="etiqueta" x="{ancho_util + 27}" y="{etiqueta}">'
            f"{escape(nombre)} {precio:.2f}</text>"
        )
    for epoch, precio, nombre in puntos:
        partes.append(
            f'<circle class="punto" cx="{x(epoch)}" cy="{y(precio)}" r="6">'
            f"<title>{escape(nombre)}: {precio:.3f} a las {hora(epoch)}</title></circle>"
        )
    partes.append("</svg>")
    return "".join(partes)


def graficos_operacion(minutos: list[Vela], op, granularidad: int) -> str:
    """Los dos gráficos de una operación. `minutos` y los precios, tal como cotiza el índice."""
    senal, barrida = op.senal, op.senal.barrida
    niveles = [
        (abs(barrida.nivel), "zona", "Zona"),
        (abs(senal.entrada), "entrada", "Entrada"),
        (abs(senal.stop), "stop", "Stop loss"),
        (abs(senal.objetivo), "objetivo", "Take profit"),
    ]
    salida = op.salida_momento - 60
    puntos = [(senal.momento, abs(senal.entrada), "Entrada"), (salida, abs(op.salida), "Salida")]
    if senal.anticipada:
        vela_barrida, marca = senal.momento - senal.momento % granularidad, "Orden llena"
        niveles.append((abs(barrida.extremo), "zona", "Giro anterior"))
        confirmacion = (senal.momento, "Orden llena")
    else:
        vela_barrida, marca = barrida.momento - granularidad, "Barrida"
        confirmacion = (barrida.momento, "Barrida confirmada")

    contexto = ventana(agrupar(minutos, granularidad), vela_barrida - 60 * granularidad,
                       salida + 10 * granularidad)[:MAXIMO_VELAS]
    # En el detalle se usa la temporalidad más fina que quepa en pantalla.
    inicio = vela_barrida - 1800
    fina = next(
        (g for g in TEMPORALIDADES if (salida - inicio) / g <= MAXIMO_VELAS - 15), 14400
    )
    detalle = ventana(agrupar(minutos, fina), inicio, salida + 10 * fina)

    partes = [f"<h3>Contexto en {TEMPORALIDADES[granularidad]}</h3>"]
    visibles = [p for p in puntos if p[0] <= contexto[-1].epoch + granularidad]
    partes.append(
        dibujar(contexto, granularidad, niveles, [(vela_barrida, marca)], visibles)
    )
    partes.append(f"<h3>Entrada y salida en {TEMPORALIDADES[fina]}</h3>")
    momentos = [confirmacion]
    if senal.cambio:
        momentos.append((senal.cambio, "Cambio de carácter"))
    partes.append(dibujar(detalle, fina, niveles, momentos, puntos))
    return "".join(partes)


def pagina(secciones: list[tuple[str, str]], descripcion: str) -> str:
    """Documento completo. secciones: (texto de la operación, gráficos)."""
    cuerpo = []
    for texto, graficos in secciones:
        titulo, *pasos = texto.split("\n")
        cuerpo.append(f"<h2>{escape(titulo.lstrip('# '))}</h2>")
        cuerpo.append("".join(f"<div>{escape(p)}</div>" for p in pasos))
        cuerpo.append(graficos)
    return (
        '<!doctype html><html lang="es"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>Operaciones del backtest</title><style>{ESTILO}</style></head><body>"
        f"<h1>Operaciones del backtest</h1><p>{escape(descripcion)}</p>{AYUDA}"
        f"{''.join(cuerpo)}</body></html>"
    )
