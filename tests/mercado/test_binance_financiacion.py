"""Pruebas de la descarga para E10.1, sin red."""

import hashlib
import io
import zipfile

from nexa.mercado import binance, velas
from nexa.mercado import binance_financiacion as descarga


def servidor(pedidas, fallar=()):
    intentos = {}

    def obtener(url):
        pedidas.append(url)
        if url.endswith(".CHECKSUM"):
            return hashlib.sha256(obtener.zips[url.removesuffix(".CHECKSUM")]).hexdigest().encode()
        intentos[url] = intentos.get(url, 0) + 1
        if any(f in url for f in fallar) and intentos[url] < 3:
            raise TimeoutError("lento")
        texto = "1577836800000,8,0.0001" if "fundingRate" in url else "1577836800000,1,2,0.5,1.5,9"
        memoria = io.BytesIO()
        with zipfile.ZipFile(memoria, "w") as z:
            z.writestr("a.csv", texto)
        obtener.zips[url] = memoria.getvalue()
        return obtener.zips[url]

    obtener.zips = {}
    return obtener


def test_solo_pide_el_descubrimiento_y_reintenta(tmp_path):
    pedidas = []
    fallos = descarga.descargar(
        tmp_path, ["BTCUSDT"], "2024-11", "2024-12", servidor(pedidas, ("spot",)), lambda _: None
    )
    assert fallos == [] and not any("2025" in u for u in pedidas)
    assert {u.split("-")[-1] for u in pedidas if u.endswith(".zip")} == {"11.zip", "12.zip"}
    assert len(velas.cargar(descarga.ruta(tmp_path, "BTCUSDT", "contado"))) == 2
    assert binance.cargar_funding(descarga.ruta(tmp_path, "BTCUSDT", "cobros"))[0].tasa == 0.0001


def test_una_serie_incompleta_no_se_guarda(tmp_path):
    fallos = descarga.descargar(tmp_path, ["BTCUSDT"], "2024-12", "2024-12", lambda _: None, lambda _: None)
    assert len(fallos) == 3
    assert not descarga.ruta(tmp_path, "BTCUSDT", "contado").exists()


def test_periodo_incluye_los_dos_extremos():
    assert descarga.periodo("2023-12", "2024-02") == [(2023, 12), (2024, 1), (2024, 2)]
