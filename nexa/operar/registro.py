"""Registro de lo que hace Nexa en automático, un archivo por candidata (datos/operar/registro/)."""

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

MARCA = re.compile(r"<!-- ordenes: ([^>]*?) -->")  # Qué órdenes recogió un informe guardado.


def en_usdt(comisiones: dict, simbolo: str, precio: float) -> float | None:
    """None si alguna comisión va en una moneda que no se sabe convertir (BNB, por ejemplo)."""
    total = 0.0
    for moneda, importe in comisiones.items():
        if moneda not in ("USDT", simbolo.removesuffix("USDT")):
            return None
        total += importe if moneda == "USDT" else importe * precio
    return total


def clave_de_orden(fila: dict) -> str:
    return f"{fila.get('cuenta')}:{fila.get('simbolo')}:{fila.get('id')}"  # Binance numera por símbolo.


def ordenes_en(texto: str) -> set[str]:
    return {c for marca in MARCA.findall(texto) for c in marca.split(",") if c}


def carpeta(raiz: Path) -> Path:
    return raiz / "datos" / "operar" / "registro"


def anotar(raiz: Path, candidata: str, momento: float, tipo: str, **datos) -> None:
    carpeta(raiz).mkdir(parents=True, exist_ok=True)
    fila = {"momento": datetime.fromtimestamp(momento, UTC).isoformat(timespec="seconds"), "tipo": tipo, **datos}
    with (carpeta(raiz) / f"{candidata}.jsonl").open("a", encoding="utf-8") as archivo:
        archivo.write(json.dumps(fila, ensure_ascii=False) + "\n")


def leer(raiz: Path, candidata: str) -> list[dict]:
    archivo = carpeta(raiz) / f"{candidata}.jsonl"
    if not archivo.is_file():
        return []
    filas = []
    for linea in archivo.read_text(encoding="utf-8").splitlines():
        try:
            filas.append(json.loads(linea))
        except ValueError:  # Una línea a medias si el equipo se apagó escribiendo.
            continue
    return filas


def informe_semanal(almacen, config: dict, ahora: float) -> str:
    """Los últimos 7 días de cada candidata frente a lo que supusieron sus pruebas. Lo guarda en el almacén.

    Añade las órdenes anteriores que ningún informe guardado haya recogido.
    """
    fin = datetime.fromtimestamp(ahora, UTC)
    desde = fin - timedelta(days=7)
    lineas = [f"# Automático en cuentas de práctica: {desde:%Y-%m-%d} a {fin:%Y-%m-%d}", "",
              "Testnet: precios y liquidez propios. Estas cifras **no** demuestran lo que pasaría en real."]
    supuestos = config["financiacion"]
    informadas, incluidas = almacen.informadas(), []
    for candidata in config["automatico"]["candidatas"]:
        todas = almacen.leer(candidata)
        filas = [f for f in todas if datetime.fromisoformat(f["momento"]) >= desde]
        antiguas = [f for f in todas if f["tipo"] == "orden" and datetime.fromisoformat(f["momento"]) < desde
                    and clave_de_orden(f) not in informadas]
        ordenes = antiguas + [f for f in filas if f["tipo"] == "orden"]
        incluidas += [clave_de_orden(f) for f in ordenes]
        lineas += ["", f"## {candidata.capitalize()}", "",
                   (f"- Órdenes: {len(ordenes)}; rechazadas por límites: {sum(f['tipo'] == 'rechazo' for f in filas)}; "
                    f"fallidas: {sum(f['tipo'] == 'fallo' for f in filas)}.")]
        if antiguas:
            lineas.append(f"- De esas órdenes, {len(antiguas)} son anteriores a la semana y no se habían informado.")
        for cuenta, comision in (("contado", "comision_contado"), ("futuros", "comision_futuros")):
            propias = [f for f in ordenes if f["cuenta"] == cuenta]
            if not propias:
                continue
            deslices = [f["deslizamiento_pb"] for f in propias if f["deslizamiento_pb"] is not None]
            conocidas = [f for f in propias if f["comision_usdt"] is not None]
            nominal = sum(f["cantidad"] * f["precio"] for f in conocidas)
            medida = f"{100 * sum(f['comision_usdt'] for f in conocidas) / nominal:.3f} %" if nominal else "sin dato"
            desliz = f"{sum(deslices) / len(deslices):.1f} pb" if deslices else "sin dato"
            despues = sum(f.get("referencia") == "posterior" and f["deslizamiento_pb"] is not None for f in propias)
            if despues:
                desliz += f", {despues} de {len(deslices)} contra el precio posterior al cierre"
            lineas.append(f"- {cuenta.capitalize()}: comisión {medida} (las pruebas: {100 * supuestos[comision]:.3f} %); "
                          f"deslizamiento medio {desliz} (las pruebas: {10_000 * supuestos['deslizamiento']:.1f} pb).")
        cobros = [f["importe"] for f in filas if f["tipo"] == "financiacion"]
        saldos = [f["saldo"] for f in filas if f["tipo"] == "saldo"]
        lineas.append(f"- Financiación cobrada: {sum(cobros):.4f} USDT en {len(cobros)} cobros.")
        if len(saldos) > 1:
            lineas.append(f"- Saldo de Binance: {saldos[0]:,.2f} → {saldos[-1]:,.2f} USD "
                          f"({100 * (saldos[-1] / saldos[0] - 1):+.2f} %; incluye el vaivén de monedas sin cubrir).")
    lineas += ["", "Pruebas de la financiación: 7,26 % anual en 2020-2024 y 1,29 % en 2025-2026 (docs/14)."]
    texto = "\n".join([*lineas, "", f"<!-- ordenes: {','.join(incluidas)} -->"]) + "\n"
    almacen.informe(ahora, texto)
    return texto
