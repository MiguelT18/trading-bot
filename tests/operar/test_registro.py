"""Pruebas del registro y del informe semanal."""

from nexa.operar import registro
from nexa.operar.almacen import Archivo
from tests.operar.test_bucle import CONFIG, bucle

AHORA = 1_800_000_000.0


def test_el_informe_compara_costes_reales_con_los_de_las_pruebas(tmp_path):
    bucle(tmp_path).ciclo()
    registro.anotar(tmp_path, "financiacion", AHORA, "financiacion", simbolo="BTCUSDT", importe=0.25)
    registro.anotar(tmp_path, "financiacion", AHORA - 30 * 86400, "financiacion", simbolo="BTCUSDT", importe=99)
    registro.anotar(tmp_path, "financiacion", AHORA, "saldo", saldo=10_100.0)
    texto = registro.informe_semanal(Archivo(tmp_path), CONFIG, AHORA)
    assert "Órdenes: 4" in texto and "0.25" in texto and "99" not in texto.split("Financiación cobrada")[1][:20]
    assert "las pruebas: 0.100 %" in texto and "deslizamiento medio 10.0 pb" in texto
    assert "+1.00 %" in texto
    assert (tmp_path / "datos" / "resultados" / "automatico_semanal.md").read_text(encoding="utf-8") == texto


def test_una_linea_a_medias_no_rompe_la_lectura(tmp_path):
    registro.anotar(tmp_path, "financiacion", AHORA, "saldo", saldo=1)
    with (registro.carpeta(tmp_path) / "financiacion.jsonl").open("a", encoding="utf-8") as archivo:
        archivo.write('{"momento": "20')
    assert len(registro.leer(tmp_path, "financiacion")) == 1


def test_el_bucle_escribe_el_informe_cada_siete_dias(tmp_path):
    avisos = []
    b = bucle(tmp_path)
    b.avisar = avisos.append
    b.ciclo()
    b.reloj = lambda: AHORA + 7 * 86400
    b.ciclo()
    assert any("informe semanal" in a for a in avisos)
