"""Pruebas de la descarga de velas y funding de Binance (sin red: un servidor inventado)."""

import hashlib
import io
import zipfile
from datetime import date

import pytest

from nexa.mercado import binance, velas
from nexa.mercado.velas import Vela

MS_2024_01 = 1704067200000  # 2024-01-01 00:00 UTC en milisegundos.


def comprimir(texto: str, nombre: str = "datos.csv") -> bytes:
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as archivo:
        archivo.writestr(nombre, texto)
    return memoria.getvalue()


def servidor(archivos: dict[str, str], estropear: set[str] = frozenset()):
    """Imita data.binance.vision: zip y su .CHECKSUM; 404 (None) si no existe."""
    pedidas = []

    def obtener(url):
        pedidas.append(url)
        base = url.removesuffix(".CHECKSUM")
        if base not in archivos:
            return None
        contenido = comprimir(archivos[base])
        if url.endswith(".CHECKSUM"):
            suma = "0" * 64 if base in estropear else hashlib.sha256(contenido).hexdigest()
            return f"{suma}  archivo.zip\n".encode()
        return contenido

    obtener.pedidas = pedidas
    return obtener


def velas_csv(inicio_ms: int, n: int, cabecera: bool = True) -> str:
    filas = ["open_time,open,high,low,close,volume,close_time"] if cabecera else []
    for i in range(n):
        t = inicio_ms + i * 300_000
        filas.append(f"{t},{100 + i},{101 + i},{99 + i},{100.5 + i},1.0,{t + 299_999}")
    return "\n".join(filas) + "\n"


def funding_csv(inicio_ms: int, tasas: list[float]) -> str:
    filas = ["calc_time,funding_interval_hours,last_funding_rate"]
    filas += [f"{inicio_ms + i * 28_800_000 + 3},8,{t}" for i, t in enumerate(tasas)]
    return "\n".join(filas) + "\n"


def test_meses_completos_hasta_el_anterior_al_actual():
    assert binance.meses("2023-11", date(2024, 2, 15)) == [(2023, 11), (2023, 12), (2024, 1)]
    assert binance.meses("2024-02", date(2024, 2, 1)) == []


def test_urls_de_data_binance_vision():
    assert binance.url_velas("BTCUSDT", 300, 2020, 1) == (
        "https://data.binance.vision/data/futures/um/monthly/klines/BTCUSDT/5m/BTCUSDT-5m-2020-01.zip"
    )
    assert binance.url_funding("BTCUSDT", 2026, 11).endswith(
        "/fundingRate/BTCUSDT/BTCUSDT-fundingRate-2026-11.zip"
    )


def test_lee_velas_con_y_sin_cabecera():
    con = binance.leer_velas(velas_csv(MS_2024_01, 2))
    sin = binance.leer_velas(velas_csv(MS_2024_01, 2, cabecera=False))
    assert con == sin == [
        Vela(1704067200, 100.0, 101.0, 99.0, 100.5),
        Vela(1704067500, 101.0, 102.0, 100.0, 101.5),
    ]


def test_marcas_en_microsegundos():
    texto = "1704067200000000,1,2,0,1,5,1704067499999999\n"
    assert binance.leer_velas(texto)[0].epoch == 1704067200


def test_funding_redondea_al_minuto_y_conserva_el_signo():
    cobros = binance.leer_funding(funding_csv(MS_2024_01, [0.0001, -0.00012359]))
    assert cobros == [
        binance.Funding(1704067200, 0.0001),
        binance.Funding(1704096000, -0.00012359),
    ]


def test_rechaza_suma_de_control_incorrecta():
    url = binance.url_velas("BTCUSDT", 300, 2024, 1)
    obtener = servidor({url: velas_csv(MS_2024_01, 3)}, estropear={url})
    with pytest.raises(binance.ErrorBinance, match="no coincide"):
        binance.bajar_mes(obtener, url)


def test_mes_inexistente_devuelve_none():
    assert binance.bajar_mes(servidor({}), "https://x/no.zip") is None


def test_zip_con_varios_csv_falla():
    memoria = io.BytesIO()
    with zipfile.ZipFile(memoria, "w") as archivo:
        archivo.writestr("a.csv", "1")
        archivo.writestr("b.csv", "2")
    with pytest.raises(binance.ErrorBinance):
        binance.descomprimir(memoria.getvalue())


def test_huecos():
    lista = [Vela(t, 1, 1, 1, 1) for t in (0, 300, 900, 1200)]
    assert binance.huecos(lista, 300) == [(300, 900)]


def test_descarga_une_y_no_repite_meses(tmp_path):
    ene = MS_2024_01
    feb = 1706745600000  # 2024-02-01
    archivos = {
        binance.url_velas("BTCUSDT", 300, 2024, 1): velas_csv(ene, 4),
        binance.url_funding("BTCUSDT", 2024, 1): funding_csv(ene, [0.0001, 0.0002]),
        binance.url_velas("BTCUSDT", 300, 2024, 2): velas_csv(feb, 2, cabecera=False),
        binance.url_funding("BTCUSDT", 2024, 2): funding_csv(feb, [-0.0001]),
    }
    obtener = servidor(archivos)
    fallos = binance.descargar(
        tmp_path, "BTCUSDT", 300, "2024-01", date(2024, 3, 5), obtener, pausa=0, avisar=lambda _: None
    )
    assert fallos == []
    guardadas = velas.cargar(velas.ruta_historico(tmp_path, "BTCUSDT", 300))
    assert len(guardadas) == 6 and guardadas == sorted(guardadas)
    cobros = binance.cargar_funding(binance.ruta_funding(tmp_path, "BTCUSDT"))
    assert [c.tasa for c in cobros] == [0.0001, 0.0002, -0.0001]

    # Segunda vez: los meses ya guardados no se piden.
    otra = servidor(archivos)
    binance.descargar(
        tmp_path, "BTCUSDT", 300, "2024-01", date(2024, 3, 5), otra, pausa=0, avisar=lambda _: None
    )
    assert otra.pedidas == []


def test_descarga_se_detiene_tras_dos_fallos_seguidos(tmp_path):
    obtener = servidor({})
    fallos = binance.descargar(
        tmp_path, "BTCUSDT", 300, "2024-01", date(2024, 6, 1), obtener, pausa=0, avisar=lambda _: None
    )
    assert fallos[-1].startswith("Detenido")
    assert len([u for u in obtener.pedidas if not u.endswith(".CHECKSUM")]) == 2
