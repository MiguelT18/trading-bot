"""Un ciclo automático: leer las cuentas, pedir a la candidata lo que quiere, pasar los límites y enviar."""

import time
from pathlib import Path

from nexa.operar import candidatas, limites, registro
from nexa.operar.almacen import Archivo, ErrorAlmacen
from nexa.operar.ordenes import ErrorCuenta

CANDIDATA = "financiacion"  # La única programada; la tendencia espera a la cuenta de IBKR.
TURNO = 180  # Segundos que dura el turno si no se renueva.


class Bucle:
    def __init__(self, raiz: Path, config: dict, cuentas: dict, avisar=lambda texto: None, reloj=time.time,
                 almacen=None, dueno: str = "local"):
        self.raiz, self.config, self.cuentas = raiz, config, cuentas
        self.avisar, self.reloj = avisar, reloj
        self.almacen, self.dueno = almacen or Archivo(raiz), dueno
        self._avisados: set[str] = set()

    def _anotar(self, tipo: str, **datos) -> None:
        self.almacen.anotar(CANDIDATA, self.reloj(), tipo, **datos)

    def _sin_permiso(self, reduce: bool) -> str | None:
        """Motivo para no enviar ahora: parada o turno de otro. Sin almacén solo se puede reducir."""
        try:
            if not self.almacen.tomar(self.dueno, TURNO):
                return "otro_nexa"
            return "parada" if self.almacen.parado() else None
        except ErrorAlmacen:
            return None if reduce else "sin_almacen"

    def _dia(self) -> str:
        return time.strftime("%Y-%m-%d", time.gmtime(self.reloj()))

    def _avisar_una_vez(self, texto: str) -> None:
        """Una vez al día."""
        if (self._dia(), texto) not in self._avisados:
            self._avisados.add((self._dia(), texto))
            self.avisar(texto)

    def ciclo(self) -> None:
        if self.almacen.parado() or CANDIDATA not in self.config["automatico"]["candidatas"]:
            return
        if not {"contado", "futuros"} <= set(self.cuentas):
            self._avisar_una_vez("Nexa: la financiación necesita las claves de contado y de futuros; no opera.")
            return
        ajustes = self.config["automatico"]
        cuentas = {n: self.cuentas[n] for n in ("contado", "futuros")}
        saldo = sum(c.saldo() for c in cuentas.values())
        saldo_del_dia = self._saldo_del_dia(saldo)
        posiciones = {(n, s): q for n, c in cuentas.items() for s, q in c.posiciones().items() if q}
        simbolos = ajustes["mercados_binance"]
        precios = {(n, s): c.precio(s) for n, c in cuentas.items() for s in simbolos}
        ajenas = sorted(s for _, s in posiciones if s not in simbolos)
        for n, s in posiciones:
            precios.setdefault((n, s), cuentas[n].precio(s))
        if ajenas:
            self._avisar_una_vez(f"Nexa: hay posiciones que no reconoce ({', '.join(ajenas)}). No abre nada.")
        pendientes = {(n, o.simbolo) for n, c in cuentas.items() for o in c.abiertas() if not o.es_stop}

        objetivos = candidatas.financiacion(
            cuentas, saldo, posiciones, precios, self.config["riesgo"], ajustes["distancia_sin_stop"],
            ajustes["coste_estimado"], self.config["financiacion"]["desbalance"],
        )
        deshechas = self.almacen.estado().get("deshechas", {})  # Una pareja deshecha no se reintenta hasta mañana.
        objetivos = [o for o in objetivos if deshechas.get(o.simbolo) != self._dia()]
        rotas = {o.pareja for o in objetivos if (o.cuenta, o.simbolo) in pendientes}
        # Primero lo que reduce riesgo; después, lo que abre.
        objetivos.sort(key=lambda o: not limites.reduce(posiciones.get((o.cuenta, o.simbolo), 0.0), o.cantidad))
        for numero, objetivo in enumerate(objetivos):
            if objetivo.pareja not in rotas and not self._ajustar(
                numero, objetivo, posiciones, precios, saldo, saldo_del_dia, bool(ajenas)
            ):
                rotas.add(objetivo.pareja)  # Si falla una pata, no se envía la otra.
        self._deshacer_cojas(posiciones, precios, pendientes, saldo, saldo_del_dia, bool(ajenas))
        self._cobros()
        self._semana()

    def _semana(self) -> None:
        """Escribe el informe una vez por semana (cada 7 días desde la primera vez)."""
        estado = self.almacen.estado()
        ultimo = estado.setdefault("informe", self.reloj())
        if self.reloj() - ultimo >= 7 * 86400:
            registro.informe_semanal(self.almacen, self.config, self.reloj())
            estado["informe"] = self.reloj()
            self.avisar("Nexa: informe semanal guardado.")
        self.almacen.guardar_estado(estado)

    def _deshacer_cojas(self, posiciones, precios, pendientes, saldo, saldo_del_dia, hay_ajenas) -> None:
        """Ninguna pata se queda sin la otra: se reduce la que sobra hasta lo que está cubierto."""
        actuales = dict(posiciones)
        for nombre in ("contado", "futuros"):
            try:  # Se relee por si una orden entró aunque se perdiera la respuesta.
                leidas = self.cuentas[nombre].posiciones()
            except ErrorCuenta:
                continue  # Se usa lo que se sabía.
            for simbolo in self.config["automatico"]["mercados_binance"]:
                actuales[nombre, simbolo] = leidas.get(simbolo, 0.0)
        for numero, simbolo in enumerate(self.config["automatico"]["mercados_binance"]):
            largo = actuales.get(("contado", simbolo), 0.0)
            corto = actuales.get(("futuros", simbolo), 0.0)
            if abs(largo) + abs(corto) == 0 or (
                largo > 0 > corto
                and abs(largo + corto) / ((largo - corto) / 2) <= self.config["financiacion"]["desbalance"]
            ):
                continue
            cubierto = max(min(largo, -corto), 0.0)
            sobra = [(c, q) for c, q in (("contado", cubierto), ("futuros", -cubierto))
                     if self.cuentas[c].redondear(simbolo, abs(q - actuales.get((c, simbolo), 0.0)), precios[c, simbolo])]
            if not sobra:
                continue  # Solo quedan restos que no se pueden operar.
            if ("contado", simbolo) in pendientes or ("futuros", simbolo) in pendientes:
                self._avisar_una_vez(f"Nexa: {simbolo} está sin cubrir y tiene una orden pendiente. Revísalo.")
                continue
            self._anotar("sin_cubrir", simbolo=simbolo, contado=largo, futuros=corto)
            self._avisar_una_vez(f"Nexa: {simbolo} quedó sin cubrir; deshace lo que sobra y no lo reintenta hoy.")
            estado = self.almacen.estado()
            estado.setdefault("deshechas", {})[simbolo] = self._dia()
            self.almacen.guardar_estado(estado)
            for cuenta, cantidad in sobra:
                objetivo = candidatas.Objetivo(cuenta, simbolo, cantidad, f"{CANDIDATA}:{simbolo}")
                if not self._ajustar(numero + 2 * len(sobra), objetivo, actuales, precios, saldo, saldo_del_dia,
                                     hay_ajenas):
                    self._avisar_una_vez(f"Nexa: no pudo deshacer {simbolo} en {cuenta}. Revísalo a mano.")

    def _saldo_del_dia(self, saldo: float) -> float:
        estado = self.almacen.estado()
        dia = self._dia()
        if estado.get("dia", [""])[0] != dia:
            estado["dia"] = [dia, saldo]
            self.almacen.guardar_estado(estado)
            self._anotar("saldo", saldo=saldo)
        return estado["dia"][1]

    def _posicion(self, clave: tuple, cantidad: float, precios: dict) -> limites.Posicion:
        cuenta, simbolo = clave
        pareja = f"{CANDIDATA}:{simbolo}" if simbolo in self.config["automatico"]["mercados_binance"] else ""
        return limites.Posicion(cuenta, simbolo, cantidad, precios[clave],
                                self.config["automatico"]["distancia_sin_stop"], pareja)

    def _ajustar(self, numero, objetivo, posiciones, precios, saldo, saldo_del_dia, hay_ajenas) -> bool:
        """Envía la orden que acerca una posición a su objetivo. False si se rechazó o falló."""
        clave = (objetivo.cuenta, objetivo.simbolo)
        cuenta, precio = self.cuentas[objetivo.cuenta], precios[clave]
        antes = posiciones.get(clave, 0.0)
        diferencia = objetivo.cantidad - antes
        cantidad = cuenta.redondear(objetivo.simbolo, abs(diferencia), precio)
        if not cantidad:
            return True
        lado = "BUY" if diferencia > 0 else "SELL"
        despues = antes + (cantidad if diferencia > 0 else -cantidad)
        libro = [self._posicion(c, q, precios) for c, q in posiciones.items() if c != clave]
        reduce = limites.reduce(antes, despues)
        motivo = self._sin_permiso(reduce)
        motivo = motivo or ("posicion_desconocida" if hay_ajenas and not reduce else None)
        motivo = motivo or limites.motivo_rechazo(
            self.config["riesgo"], libro, self._posicion(clave, despues, precios), antes, saldo, saldo_del_dia,
            self.config["automatico"]["coste_estimado"],
        )
        pedida = {"cuenta": objetivo.cuenta, "simbolo": objetivo.simbolo, "lado": lado, "cantidad_pedida": cantidad}
        if motivo:
            self._anotar("rechazo", motivo=motivo, **pedida)
            self._avisar_una_vez(f"Nexa: orden de {objetivo.simbolo} en {objetivo.cuenta} rechazada ({motivo}).")
            return False
        identificador = f"nx-{objetivo.simbolo[:3]}-{objetivo.cuenta[0]}{numero}-{int(self.reloj() * 1000)}"
        try:
            hecho = cuenta.enviar(objetivo.simbolo, lado, cantidad, identificador,
                                  reducir=reduce and objetivo.cuenta == "futuros")
        except ErrorCuenta as error:
            # Si la orden llegó a entrar, el siguiente ciclo lo ve en las posiciones: no se duplica.
            self._anotar("fallo", error=str(error), **pedida)
            self._avisar_una_vez(f"Nexa: falló una orden de {objetivo.simbolo} en {objetivo.cuenta}.")
            return False
        signo = 1 if lado == "BUY" else -1
        desliz = signo * (hecho.precio / precio - 1) * 10_000 if hecho.precio else None
        self._anotar("orden", id=hecho.id, cantidad=hecho.cantidad, precio_esperado=precio, precio=hecho.precio,
                     deslizamiento_pb=desliz, comisiones=hecho.comisiones,
                     comision_usdt=_en_usdt(hecho.comisiones, objetivo.simbolo, hecho.precio), **pedida)
        posiciones[clave] = antes + signo * hecho.cantidad
        return hecho.cantidad >= cantidad * 0.999

    def _cobros(self) -> None:
        """Anota la financiación cobrada o pagada desde la última vez."""
        estado = self.almacen.estado()
        desde = estado.get("cobros_desde", int(self.reloj() * 1000))
        nuevos = self.cuentas["futuros"].cobros(desde)
        for cobro in nuevos:
            self._anotar("financiacion", simbolo=cobro["simbolo"], importe=cobro["importe"])
        estado["cobros_desde"] = max([desde, *(c["momento"] + 1 for c in nuevos)])
        self.almacen.guardar_estado(estado)


def _en_usdt(comisiones: dict, simbolo: str, precio: float) -> float | None:
    """None si alguna comisión va en una moneda que no se sabe convertir (BNB, por ejemplo)."""
    total = 0.0
    for moneda, importe in comisiones.items():
        if moneda not in ("USDT", simbolo.removesuffix("USDT")):
            return None
        total += importe if moneda == "USDT" else importe * precio
    return total
