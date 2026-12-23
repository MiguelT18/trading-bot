"""Pruebas de los titulares: qué se acepta de un canal, a qué mercado toca cada uno y la caché. Sin red."""

from email.utils import formatdate

import pytest

from nexa.mercado import noticias

AHORA = 1_800_000_000.0


def canal(*items) -> bytes:
    cuerpo = "".join(
        f"<item><title>{t}</title><link>{e}</link><pubDate>{formatdate(AHORA - hace)}</pubDate></item>"
        for t, e, hace in items
    )
    return f"<rss><channel>{cuerpo}</channel></rss>".encode()


class Red:
    def __init__(self, paginas):
        self.paginas, self.pedidas, self.fallar = paginas, [], False

    def __call__(self, url):
        self.pedidas.append(url)
        if self.fallar:
            raise OSError("sin red")
        return self.paginas.get(url, canal())


def test_solo_enlaces_https_y_sin_etiquetas():
    crudo = canal(("El &lt;b&gt;oro&lt;/b&gt; sube", "https://a.es/1", 0), ("Malo", "javascript:alert(1)", 0))
    assert noticias.leer(crudo, noticias.FXSTREET) == [
        {"titulo": "El oro sube", "fuente": "FXStreet", "enlace": "https://a.es/1", "hora": int(AHORA)}
    ]


def test_rechaza_entidades():
    with pytest.raises(ValueError):
        noticias.leer(b'<!DOCTYPE x [<!ENTITY a "a">]><rss/>', noticias.FXSTREET)


def test_a_cada_mercado_lo_suyo_y_reciente():
    red = Red({
        noticias.FXSTREET.url: canal(
            ("El Oro cae", "https://a.es/1", 100),
            ("El tesoro de Japón", "https://a.es/2", 50),  # «tesoro» no es «oro».
            ("El oro de hace una semana", "https://a.es/3", 7 * 86400),
        ),
        noticias.FED.url: canal(("FOMC statement", "https://f.gov/1", 200)),
    })
    n = noticias.Noticias(red, lambda: AHORA)
    assert [t["titulo"] for t in n.de("XAUUSD", 5)] == ["El Oro cae", "FOMC statement"]
    assert n.de("Volatility 75 Index", 5) == []


def test_guarda_y_conserva_lo_anterior_si_falla():
    hora = [AHORA]
    red = Red({noticias.FXSTREET.url: canal(("El DAX baja", "https://a.es/1", 0))})
    n = noticias.Noticias(red, lambda: hora[0])
    assert len(n.de("Germany 40", 5)) == 1
    n.de("Germany 40", 5)
    assert len(red.pedidas) == 1  # De la caché.
    red.fallar, hora[0] = True, AHORA + noticias.CADUCIDAD + 1
    assert len(n.de("Germany 40", 5)) == 1


def test_primero_lo_que_nombra_el_mercado():
    generales = [(f"La Fed habla {i}", f"https://a.es/{i}", i) for i in range(4)]
    red = Red({noticias.FXSTREET.url: canal(*generales, ("El oro cae", "https://a.es/oro", 500))})
    titulos = [t["titulo"] for t in noticias.Noticias(red, lambda: AHORA).de("XAUUSD", 5)]
    assert titulos == ["La Fed habla 0", "La Fed habla 1", "El oro cae"]
