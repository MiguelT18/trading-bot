"""El perfil del trader: cuentas sencillas sobre lo que ha guardado y preguntado. Describe, no predice (E12.1)."""

from collections import Counter
from statistics import median

MUESTRA_PEQUENA = 30  # Con menos operaciones cerradas, las tasas cambian mucho de una a otra (supuesto).


def _mas(valores: list[str]) -> list[list]:
    return [list(par) for par in Counter(valores).most_common(3)]


def calcular(operaciones: list[dict], preguntas: list[dict]) -> dict:
    cerradas = [o for o in operaciones if o.get("resultado_r") is not None]
    resultados = [float(o["resultado_r"]) for o in cerradas]
    relaciones = [
        abs(o["objetivo"] - o["entrada"]) / abs(o["entrada"] - o["stop"])
        for o in operaciones if o.get("objetivo") and o["entrada"] != o["stop"]
    ]
    total = len(operaciones)
    perfil = {
        "operaciones": total,
        "abiertas": total - len(cerradas),
        "cerradas": len(cerradas),
        "preguntas": len(preguntas),
        "mercados": _mas([o["mercado"] for o in operaciones]),
        "temporalidades": _mas([o["temporalidad"] for o in operaciones]),
        "preguntas_mercados": _mas([p["mercado"] for p in preguntas]),
        "compras": sum(o["direccion"] == "compra" for o in operaciones),
        "ventas": sum(o["direccion"] == "venta" for o in operaciones),
        "relacion_mediana": round(median(relaciones), 2) if relaciones else None,
        "perdida_mediana_usd": round(median(o["perdida_usd"] for o in operaciones), 2) if total else None,
        "con_motivo_pct": round(100 * sum(bool(o.get("motivo")) for o in operaciones) / total) if total else None,
        "aciertos_pct": round(100 * sum(r > 0 for r in resultados) / len(resultados)) if resultados else None,
        "r_media": round(sum(resultados) / len(resultados), 2) if resultados else None,
        "r_total": round(sum(resultados), 2) if resultados else None,
        "aviso": None,
    }
    if len(cerradas) < MUESTRA_PEQUENA:
        perfil["aviso"] = (
            f"Con {len(cerradas)} {'operación cerrada' if len(cerradas) == 1 else 'operaciones cerradas'} "
            "todavía no se puede sacar una conclusión: "
            f"hacen falta al menos {MUESTRA_PEQUENA}."
        )
    return perfil
