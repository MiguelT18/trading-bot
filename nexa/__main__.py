"""Punto de entrada: python -m nexa <orden>."""

import argparse
import asyncio
import time
from pathlib import Path

import websockets
import yaml

from nexa.analisis import filtros, senales
from nexa.laboratorio import (
    btc,
    btc_datos,
    btc_entradas,
    btc_ia,
    btc_miedo,
    btc_publico,
    btc_reglas,
    btc_reserva,
    btc_tendencia,
    financiacion,
    informe,
    multiactivo,
    temporalidades,
)
from nexa.mercado import (
    binance,
    binance_financiacion,
    binance_metricas,
    deriv,
    diarios,
    miedo,
    velas,
)
from nexa.operar import cuentas, parada, proceso, registro
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo
from nexa.servidor import api as servidor

RAIZ = Path(__file__).resolve().parents[1]  # config.yaml y datos/ están en la raíz.
DIA = 86400
ERRORES = (deriv.ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException)
MAXIMO_FALLOS_SEGUIDOS = 2


async def descargar_archivo(
    pedir: deriv.Pedir, simbolo: str, granularidad: int, dias: int, codigo: str | None = None
) -> None:
    ahora = int(time.time())
    desde = ahora - dias * DIA
    archivo = velas.ruta_historico(RAIZ, simbolo, granularidad)
    todas = velas.cargar(archivo) if archivo.exists() else []
    nuevas_total = 0
    for inicio, fin, a_medias in velas.tramos_pendientes(todas, granularidad, desde, ahora):
        anteriores = todas

        def guardar_avance(nuevas, anteriores=anteriores):
            velas.guardar(archivo, velas.unir(anteriores, nuevas, desde))

        nuevas = await deriv.descargar_velas(
            pedir,
            codigo or simbolo,
            granularidad,
            inicio,
            min(fin, ahora),
            al_avanzar=guardar_avance if a_medias else None,
        )
        nuevas_total += len(nuevas)
        todas = velas.unir(anteriores, nuevas, desde)
    todas = velas.unir(todas, [], desde)
    velas.guardar(archivo, todas)
    print(
        f"{simbolo:<10} {granularidad:>5}s  {len(todas):>6} velas "
        f"({nuevas_total} nuevas)  {archivo.name}",
        flush=True,
    )


async def descargar(config: dict, conectar=deriv.con_conexion) -> list[str]:
    """Descarga el histórico. Se detiene si fallan varios archivos seguidos."""
    periodos = ((DIA, config["historico"]["dias_1d"]), (60, config["historico"]["dias_1m"]))
    tareas = [(s, g, d) for s in config["mercados"] for g, d in periodos]
    # Primero lo que falta del todo, por si Deriv deja de responder a mitad.
    tareas.sort(key=lambda t: velas.ruta_historico(RAIZ, t[0], t[1]).exists())
    fallos: list[str] = []

    async def trabajo(pedir: deriv.Pedir) -> None:
        seguidos = 0
        for simbolo, granularidad, dias in tareas:
            try:
                await descargar_archivo(
                    pedir, simbolo, granularidad, dias, config["mercados"][simbolo]["deriv"]
                )
                seguidos = 0
            except ERRORES as error:
                fallos.append(f"{simbolo} {granularidad}s: {error}")
                print(f"{simbolo:<10} {granularidad:>5}s  FALLÓ", flush=True)
                seguidos += 1
                if seguidos >= MAXIMO_FALLOS_SEGUIDOS:
                    fallos.append("Detenido: varios fallos seguidos. No conviene insistir.")
                    return

    await conectar(trabajo)
    return fallos


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m nexa", description=__doc__)
    ordenes = parser.add_subparsers(dest="orden", required=True)
    ordenes.add_parser("descargar", help="baja el histórico de velas")
    ordenes.add_parser(
        "descargar-binance", help="baja velas, funding y métricas de BTCUSDT perpetuo (data.binance.vision)"
    )
    backtest = ordenes.add_parser("backtest", help="compara las variantes con el histórico")
    backtest.add_argument(
        "--ejemplo", action="store_true", help="narra operaciones de la mejor combinación"
    )
    backtest.add_argument(
        "--entrada", choices=senales.ENTRADAS, help="centrar el informe en un tipo de entrada"
    )
    backtest.add_argument(
        "--tramo",
        choices=("validacion", "reserva"),
        default="validacion",
        help="tramo que se compara con el entrenamiento; la reserva solo se puede mirar una vez",
    )
    backtest.add_argument(
        "--filtro",
        action="append",
        choices=sorted(filtros.FILTROS),
        default=[],
        help="activa un filtro de descarte (se puede repetir); sustituye a filtros_activos",
    )
    tendencia = ordenes.add_parser(
        "temporalidades", help="compara la tendencia de un activo en 1D, 4H, 1H, 30m, 15m y 1m"
    )
    tendencia.add_argument("--mercado", help="un solo mercado; sin él, cada uno por separado")
    tendencia.add_argument("--n", type=int, default=20, help="velas medidas en cada temporalidad")
    ordenes.add_parser(
        "btc", help="medición base en BTC: esperanza sin reglas y efecto de la liquidez y la estructura"
    )
    ordenes.add_parser(
        "btc-reglas", help="reglas de liquidez en BTC en 1H y 4H: walk-forward en R contra el azar"
    )
    ordenes.add_parser(
        "btc-entradas", help="entradas anticipada y pullback en BTC, contra el azar"
    )
    ordenes.add_parser(
        "btc-datos", help="¿cambian funding, interés abierto, ratios o el calendario macro el movimiento de BTC?"
    )
    ordenes.add_parser("btc-ia", help="LightGBM en BTC con todos los datos: walk-forward en R contra el azar")
    ordenes.add_parser("btc-publico", help="la señal del público en 4H, contra el azar")
    ordenes.add_parser("btc-tendencia", help="la señal del público frente a compras tras subidas")
    reserva = ordenes.add_parser(  # Sin abreviaturas: `--a` no puede abrir la reserva.
        "btc-reserva", allow_abbrev=False, help="ensaya la evaluación de la reserva de BTC"
    )
    reserva.add_argument(
        "--abrir-reserva", action="store_true", help="la mira de verdad, una sola vez y con permiso de Miguel"
    )
    ordenes.add_parser("descargar-miedo", help="baja el índice de miedo y codicia de alternative.me")
    ordenes.add_parser("btc-miedo", help="miedo y codicia como señal en BTC, contra el azar")
    ordenes.add_parser("descargar-multiactivo", help="cierres diarios de la cesta de la etapa 9")
    ordenes.add_parser("multiactivo", help="seguimiento de tendencia en varios mercados (solo descubrimiento)")
    ordenes.add_parser("descargar-financiacion", help="contado, perpetuo y financiación de la etapa 10")
    ordenes.add_parser("financiacion", help="cobrar la financiación de futuros (solo descubrimiento)")
    confirmacion = ordenes.add_parser(  # Sin abreviaturas: `--a` no puede abrirla.
        "financiacion-confirmacion", allow_abbrev=False, help="ensaya la confirmación de la etapa 10"
    )
    confirmacion.add_argument(
        "--abrir-confirmacion", action="store_true", help="la mira de verdad, una sola vez y con permiso de Miguel"
    )
    ordenes.add_parser("saldo", help="saldo y posiciones de las cuentas de práctica")
    ordenes.add_parser("parar", help="botón de parada: cancela y cierra todo en las cuentas de práctica")
    ordenes.add_parser("reanudar", help="quita la marca de parada")
    ordenes.add_parser("operar", help="bucle automático en las cuentas de práctica")
    ordenes.add_parser("vigilar", help="arranca «operar» y lo reinicia y avisa si se cae")
    ordenes.add_parser("informe-semanal", help="resume los últimos 7 días del automático")
    web = ordenes.add_parser("servir", help="arranca la API que usa la interfaz de zentora/")
    web.add_argument("--puerto", type=int, default=8765)
    argumentos = parser.parse_args()
    config = yaml.safe_load((RAIZ / "config.yaml").read_text(encoding="utf-8"))
    if argumentos.orden == "saldo":
        try:
            for nombre, cuenta in cuentas.abrir(RAIZ, config).items():
                abiertas = {s: q for s, q in cuenta.posiciones().items() if q}
                print(f"{nombre:<8} {cuenta.saldo():,.2f} USD  posiciones: {abiertas or 'ninguna'}")
        except (Bloqueo, ErrorCuenta) as error:
            raise SystemExit(str(error)) from None
        return
    if argumentos.orden == "parar":
        parada.activar(RAIZ)  # Primero la marca: desde ya no se abre nada.
        fallos: list[str] = []
        try:
            fallos += parada.cerrar_todo(cuentas.abrir(RAIZ, config, fallos=fallos))
        except Bloqueo as error:
            fallos.append(str(error))
        if fallos:
            raise SystemExit("Nexa queda parada, pero REVISA A MANO:\n  " + "\n  ".join(fallos))
        print("Nexa parada: órdenes canceladas y posiciones cerradas. Para volver: python -m nexa reanudar")
        return
    if argumentos.orden == "reanudar":
        parada.reanudar(RAIZ)
        print("Marca de parada quitada.")
        return
    if argumentos.orden == "operar":
        raise SystemExit(proceso.operar(RAIZ, config))
    if argumentos.orden == "vigilar":
        try:
            raise SystemExit(proceso.vigilar(RAIZ, config["automatico"]["intervalo_s"], proceso.avisador(RAIZ)))
        except KeyboardInterrupt:
            return
    if argumentos.orden == "informe-semanal":
        print(registro.informe_semanal(RAIZ, config, time.time()))
        return
    if argumentos.orden == "descargar-binance":
        datos = config["binance"]
        fallos = binance.descargar(RAIZ, datos["simbolo"], datos["granularidad"], datos["desde"])
        fallos += binance_metricas.descargar(RAIZ, datos["simbolo"])
        if fallos:
            raise SystemExit("No se pudo completar la descarga de:\n  " + "\n  ".join(fallos))
        return
    if argumentos.orden == "btc-entradas":
        print(btc_entradas.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-datos":
        print(btc_datos.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-ia":
        print(btc_ia.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-reglas":
        print(btc_reglas.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc":
        print(btc.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-publico":
        print(btc_publico.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-tendencia":
        print(btc_tendencia.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "btc-reserva":
        print(btc_reserva.ejecutar(RAIZ, config, argumentos.abrir_reserva))
        return
    if argumentos.orden == "descargar-miedo":
        lista = miedo.descargar(RAIZ)
        print(f"{len(lista)} días guardados en {miedo.ruta(RAIZ)}")
        return
    if argumentos.orden == "btc-miedo":
        print(btc_miedo.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "descargar-multiactivo":
        datos = config["multiactivo"]
        fallos = diarios.descargar(RAIZ, datos["mercados"], datos["fin_descubrimiento"])
        if fallos:
            raise SystemExit("No se pudo completar la descarga de:\n  " + "\n  ".join(fallos))
        return
    if argumentos.orden == "multiactivo":
        print(multiactivo.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "descargar-financiacion":
        datos = config["financiacion"]
        financiacion.exigir_descubrimiento(datos)
        fallos = binance_financiacion.descargar(RAIZ, datos["mercados"], datos["desde"], datos["hasta"])
        if fallos:
            raise SystemExit("No se pudo completar la descarga de:\n  " + "\n  ".join(fallos))
        return
    if argumentos.orden == "financiacion":
        print(financiacion.ejecutar(RAIZ, config))
        return
    if argumentos.orden == "financiacion-confirmacion":
        print(financiacion.confirmar(RAIZ, config, argumentos.abrir_confirmacion))
        return
    if argumentos.orden == "servir":
        servidor.servir(argumentos.puerto, config)
        return

    if argumentos.orden == "temporalidades":
        activos = [argumentos.mercado] if argumentos.mercado else list(config["mercados"])
        for activo in activos:
            datos = temporalidades.series(RAIZ, activo)
            resumen = temporalidades.analizar(activo, datos, argumentos.n)
            print("\n".join(temporalidades.mostrar(resumen)), end="\n\n")
        return
    if argumentos.orden == "backtest":
        informe.ejecutar(
            RAIZ, config, ejemplo=argumentos.ejemplo, entrada=argumentos.entrada,
            tramo=argumentos.tramo,
            filtros=tuple(argumentos.filtro),
        )
        return
    fallos = asyncio.run(descargar(config))
    if fallos:
        raise SystemExit(
            "No se pudo completar la descarga de:\n  "
            + "\n  ".join(fallos)
            + "\nLo ya guardado se conserva. Vuelve a ejecutar la orden más tarde."
        )


if __name__ == "__main__":
    main()
