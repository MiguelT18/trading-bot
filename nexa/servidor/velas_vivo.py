"""Velas recientes de Deriv para el gráfico, con la vela en formación y una caché corta."""

import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterable
from concurrent.futures import Future

import websockets

from nexa.mercado.deriv import ErrorDeriv
from nexa.servidor.conexion_deriv import Conexion
from nexa.servidor.cupos import Cupos, cubo_de

TEMPORALIDADES = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1H": 3600,
    "4H": 14400,
    "1D": 86400,
}
CANTIDAD = 1000
MAXIMO_GUARDADAS = 60  # Combinaciones de mercado y temporalidad en memoria.
RESERVA_HISTORICO = 10  # Huecos del cupo de historial que la precarga deja para lo que se está mirando.
CADUCIDAD = 4.0  # Segundos que vale una respuesta: varias pestañas comparten la petición.
CADUCIDAD_PRECIO = 60.0  # La lista de mercados.
REINTENTO_PRECIO = 5.0  # Un precio que falla se vuelve a pedir pronto.
BLOQUE_PRECIOS = 20
INTERES = 15.0  # Segundos sin mirar un mercado para dejar de seguir su precio.
SILENCIO = 30.0  # Sin precios nuevos en este tiempo, lo guardado vuelve a caducar.
ESPERA_FLUJO = 60.0  # Tras un rechazo (mercado cerrado) no se vuelve a pedir antes.
RESERVA = 40  # Huecos del cupo general que los precios dejan siempre libres para el gráfico y el chat.
PAUSAS_POR_EXCESO = (2.0, 4.0, 8.0)  # Si Deriv rechaza por exceso.
FALLOS = (ErrorDeriv, OSError, TimeoutError, websockets.WebSocketException, ValueError, KeyError)


def en_segundo_plano(tarea: Callable[[], None]) -> None:
    threading.Thread(target=tarea, daemon=True).start()


class Velas:
    """Entrega las últimas velas de un mercado en el formato que usa el gráfico.

    `simbolos`: nombre del mercado → código en la API pública de Deriv.
    """

    def __init__(
        self,
        simbolos: dict[str, str],
        pedir: Callable[[dict], dict] | None = None,  # Para las pruebas; sin ella, la conexión con Deriv.
        reloj: Callable[[], float] = time.monotonic,
        dormir: Callable[[float], None] = time.sleep,
        hora: Callable[[], float] = time.time,
        lanzar: Callable[[Callable[[], None]], None] = en_segundo_plano,
        flujo=None,  # Precios en vivo: `seguir`, `dejar` y `activo`. Sin `pedir`, la propia conexión.
    ):
        self.simbolos = simbolos
        self._reloj, self._dormir, self._hora, self._lanzar = reloj, dormir, hora, lanzar
        if pedir is None:
            conexion = Conexion()
            self._pedir_varias, flujo = conexion.pedir_varias, flujo or conexion
        else:
            self._pedir_varias = lambda m: [pedir(x) for x in m]
        self._flujo = flujo
        if flujo is not None:
            flujo.al_tick, flujo.al_perder = self._al_tick, self._al_perder
        self._mercado_de = {codigo: mercado for mercado, codigo in simbolos.items()}
        self._interes: dict[str, float] = {}  # Mercados seguidos y cuándo se miraron por última vez.
        self._rechazados: dict[str, float] = {}
        self._ultimo_tick: dict[str, float] = {}
        self._vivas: set[tuple[str, str]] = set()  # Guardadas al día con cada precio que llega.
        self._por_confirmar: set[tuple[str, str]] = set()  # Ha cerrado una vela: falta la oficial.
        self._cache: OrderedDict[tuple[str, str], tuple[float, list[dict]]] = OrderedDict()
        self._precios: dict[str, tuple[float, dict | None]] = {}
        self._cupos = Cupos()
        self._turno = threading.Lock()  # Solo para las cuentas: nunca se tiene cogido mientras se espera a Deriv.
        self._en_vuelo: dict[tuple[str, str], Future] = {}  # Lo pedido y sin contestar, para compartirlo.
        self._renovando = 0  # Bloques de precios que faltan por llegar.

    def ultimas(
        self, mercado: str, temporalidad: str, edad: float = CADUCIDAD, precarga: bool = False
    ) -> list[dict]:
        """Las velas, con la que está en formación. `edad`: segundos que puede tener lo guardado.

        `precarga`: se piden por si acaso; vacío si gastaría lo que queda para lo que sí se mira.
        """
        clave = self._clave(mercado, temporalidad)
        if precarga and clave not in self._cache and cubo_de(self._mensaje(mercado, temporalidad, CANTIDAD)) == "historico":
            with self._turno:
                if self._cupos.libres("historico", self._reloj()) <= RESERVA_HISTORICO:
                    return []
        return self._traer([clave], lambda c: self._reciente(c, edad))[clave]

    def interesa(self, mercados: Iterable[str]) -> None:
        """Se están mirando: se sigue su precio y se deja el de los que ya no se miran."""
        with self._turno:
            ahora = self._reloj()
            if self._flujo is None:
                return
            for mercado in mercados:
                if mercado not in self.simbolos:
                    continue
                if mercado not in self._interes:
                    if ahora < self._rechazados.get(mercado, 0) or self._cupos.libres("general", ahora) <= RESERVA // 2:
                        continue
                    self._cupos.apartar(["general"], ahora)
                    self._flujo.seguir(self.simbolos[mercado])
                self._interes[mercado] = ahora
        self.caducar()

    def caducar(self) -> None:
        with self._turno:
            ahora = self._reloj()
            for mercado in [m for m, visto in self._interes.items() if ahora - visto > INTERES]:
                del self._interes[mercado]
                self._flujo.dejar(self.simbolos[mercado])
                self._soltar(mercado)

    def _soltar(self, mercado: str) -> None:
        self._vivas -= {c for c in self._vivas if c[0] == mercado}
        self._ultimo_tick.pop(mercado, None)

    def _al_perder(self, simbolo: str) -> None:
        with self._turno:
            mercado = self._mercado_de[simbolo]
            self._soltar(mercado)  # Lo que falte se pide antes de volver a darlo por bueno.
            if not self._flujo.activo(simbolo):
                self._interes.pop(mercado, None)
                self._rechazados[mercado] = self._reloj() + ESPERA_FLUJO

    def _al_tick(self, simbolo: str, hora: int, precio: float) -> None:
        with self._turno:
            mercado = self._mercado_de[simbolo]
            self._ultimo_tick[mercado] = self._reloj()
            for clave in [c for c in self._vivas if c[0] == mercado and c in self._cache]:
                pedida, velas = self._cache[clave]
                duracion = TEMPORALIDADES[clave[1]]
                apertura, ultima = hora - hora % duracion, velas[-1]
                if apertura == ultima["time"]:
                    nueva = {
                        **ultima, "close": precio,
                        "high": max(ultima["high"], precio), "low": min(ultima["low"], precio),
                    }
                    self._cache[clave] = (pedida, [*velas[:-1], nueva])
                elif apertura > ultima["time"]:
                    self._por_confirmar.add(clave)
                    if apertura == ultima["time"] + duracion:  # Con un hueco no se inventa: se pide.
                        nueva = {"time": apertura, **dict.fromkeys(("open", "high", "low", "close"), precio)}
                        self._cache[clave] = (pedida, [*velas, nueva][-CANTIDAD:])
            guardado = self._precios.get(mercado)
            if guardado and guardado[1]:
                self._precios[mercado] = (guardado[0], {**guardado[1], "precio": precio})

    def al_dia(self, mercado: str, temporalidad: str) -> list[dict]:
        """Las velas para el análisis, que solo mira las cerradas: valen hasta que cierre la que se estaba formando."""
        clave = self._clave(mercado, temporalidad)
        if self._sin_cierre_nuevo(clave):
            return self._cache[clave][1]
        return self.ultimas(mercado, temporalidad)

    def preparar(self, mercado: str, temporalidades: Iterable[str], actual: str | None = None) -> None:
        """Pide de una vez lo que falte, para no abrir una conexión por temporalidad.

        De `actual` se quiere además el precio de ahora: vale lo que tenga menos de 10 s.
        """
        claves = [self._clave(mercado, t) for t in dict.fromkeys(temporalidades)]
        self._traer(claves, lambda c: self._reciente(c, 10) if c[1] == actual else self._sin_cierre_nuevo(c))

    def precios(self, pedidos: Iterable[str] | None = None) -> list[dict]:
        """El último precio y el cierre del día anterior de cada mercado, sin esperar a Deriv.

        Solo se piden y se entregan los de `pedidos` (todos si no se dice).

        Contesta con lo que tiene y renueva por detrás lo caducado, todo junto. `pendiente`: todavía no se ha pedido.
        """
        mirados = list(self.simbolos) if pedidos is None else [m for m in dict.fromkeys(pedidos) if m in self.simbolos]
        with self._turno:
            ahora = self._reloj()
            if not self._renovando:
                caducados = [
                    m for m in mirados
                    if m not in self._precios or ahora - self._precios[m][0] >= CADUCIDAD_PRECIO
                ]
                caducados.sort(key=lambda m: self._precios.get(m, (float("-inf"),))[0])
                lote = caducados[: max(0, self._cupos.libres("general", ahora) - RESERVA)]
                bloques = [lote[i : i + BLOQUE_PRECIOS] for i in range(0, len(lote), BLOQUE_PRECIOS)]
                self._renovando = len(bloques)
            else:
                bloques = []
        for bloque in bloques:  # A la vez: cada uno se ve en cuanto llega.
            self._lanzar(lambda b=bloque: self._renovar_bloque(b))
        return [
            {
                "mercado": m,
                **(self._precios.get(m, (0, None))[1] or {"precio": None, "anterior": None}),
                "pendiente": m not in self._precios,
            }
            for m in mirados
        ]

    def _renovar_bloque(self, bloque: list[str]) -> None:
        respuestas: list[dict] = []
        try:
            respuestas = self._a_deriv([self._mensaje(m, "1D", 2) for m in bloque])
        except FALLOS:
            pass
        finally:
            for i, mercado in enumerate(bloque):
                dato = self._precios.get(mercado, (0, None))[1]  # Si falla, se queda el que había.
                pedido = self._reloj() - CADUCIDAD_PRECIO + REINTENTO_PRECIO
                try:
                    dias = self._velas(mercado, respuestas[i])
                    if len(dias) == 2:
                        dato, pedido = {"precio": dias[1]["close"], "anterior": dias[0]["close"]}, self._reloj()
                except (IndexError, *FALLOS):
                    pass
                self._precios[mercado] = (pedido, dato)
            with self._turno:
                self._renovando -= 1

    def _clave(self, mercado: str, temporalidad: str) -> tuple[str, str]:
        if mercado not in self.simbolos or temporalidad not in TEMPORALIDADES:
            raise ValueError("Mercado o temporalidad desconocidos.")
        return mercado, temporalidad

    def _reciente(self, clave: tuple[str, str], edad: float) -> bool:
        if clave in self._por_confirmar:
            return False
        silencio = self._reloj() - self._ultimo_tick.get(clave[0], float("-inf"))
        if clave in self._vivas and clave in self._cache and silencio < SILENCIO:
            return True
        guardada = self._cache.get(clave)
        return guardada is not None and self._reloj() - guardada[0] < edad

    def _sin_cierre_nuevo(self, clave: tuple[str, str]) -> bool:
        if clave in self._por_confirmar:
            return False
        guardada = self._cache.get(clave)
        return bool(guardada and guardada[1]) and self._hora() < guardada[1][-1]["time"] + TEMPORALIDADES[clave[1]]

    def _guardar(self, clave: tuple[str, str], velas: list[dict]) -> list[dict]:
        with self._turno:
            self._cache[clave] = (self._reloj(), velas)
            self._cache.move_to_end(clave)
            while len(self._cache) > MAXIMO_GUARDADAS:  # La que lleva más tiempo sin usarse.
                vieja, _ = self._cache.popitem(last=False)
                self._vivas.discard(vieja)
        return velas

    def _faltan(self, clave: tuple[str, str]) -> int:
        """Cuántas velas pedir: desde la última guardada (que se vuelve a comprobar) hasta ahora."""
        guardada = self._cache.get(clave)
        if not guardada or not guardada[1]:
            return CANTIDAD
        pasadas = int((self._hora() - guardada[1][-1]["time"]) // TEMPORALIDADES[clave[1]])
        return min(CANTIDAD, max(0, pasadas) + 2)

    def _juntar(self, clave: tuple[str, str], nuevas: list[dict], pedidas: int) -> list[dict] | None:
        """Las guardadas más las recién llegadas; None si entre ambas queda un hueco y hay que pedirlo todo."""
        guardada = self._cache.get(clave)
        if pedidas >= CANTIDAD or not guardada:
            return nuevas
        antes = guardada[1]
        if not nuevas:
            return antes
        if nuevas[0]["time"] > antes[-1]["time"]:
            return None
        return ([v for v in antes if v["time"] < nuevas[0]["time"]] + nuevas)[-CANTIDAD:]

    def _mensaje(self, mercado: str, temporalidad: str, cantidad: int) -> dict:
        return {
            "ticks_history": self.simbolos[mercado],
            "style": "candles",
            "granularity": TEMPORALIDADES[temporalidad],
            "end": "latest",
            "count": cantidad,
        }

    def _traer(
        self, claves: list[tuple[str, str]], sirve: Callable[[tuple[str, str]], bool]
    ) -> dict[tuple[str, str], list[dict]]:
        """Lo guardado que sirva y lo demás de Deriv. Quien pide lo mismo a la vez comparte la petición."""
        listas, esperas, mias = {}, {}, []
        with self._turno:
            for clave in claves:
                if sirve(clave):
                    self._cache.move_to_end(clave)
                    listas[clave] = self._cache[clave][1]
                    continue
                if clave not in self._en_vuelo:
                    self._en_vuelo[clave] = Future()
                    mias.append(clave)
                esperas[clave] = self._en_vuelo[clave]
        if mias:
            try:
                pedir = {clave: self._faltan(clave) for clave in mias}
                with self._turno:  # Las que ya tenían precio en vivo al pedirlas quedarán al día.
                    seguidas = {
                        c for c in mias if c[0] in self._ultimo_tick and self._flujo.activo(self.simbolos[c[0]])
                    }
                    self._por_confirmar -= set(mias)
                while pedir:  # La segunda vuelta, rara, es para los que dejaron un hueco.
                    claves_ = list(pedir)
                    respuestas = self._a_deriv([self._mensaje(m, t, pedir[m, t]) for m, t in claves_])
                    huecos = {}
                    for clave, respuesta in zip(claves_, respuestas, strict=True):
                        try:
                            juntas = self._juntar(clave, self._velas(clave[0], respuesta), pedir[clave])
                            if juntas is None:
                                huecos[clave] = CANTIDAD
                            else:
                                esperas[clave].set_result(self._guardar(clave, juntas))
                                if clave in seguidas and juntas:
                                    with self._turno:
                                        self._vivas.add(clave)
                        except FALLOS as error:
                            esperas[clave].set_exception(error)
                    pedir = huecos
            except BaseException as error:  # Nadie puede quedarse esperando una petición abandonada.
                for clave in mias:
                    if not esperas[clave].done():
                        esperas[clave].set_exception(error)
                raise
            finally:
                with self._turno:
                    for clave in mias:
                        del self._en_vuelo[clave]
        return {**listas, **{clave: espera.result() for clave, espera in esperas.items()}}

    def _a_deriv(self, mensajes: list[dict]) -> list[dict]:
        """Envía respetando los cupos. Lo que Deriv rechace por exceso se repite más despacio."""
        respuestas = self._enviar(mensajes)
        for pausa in PAUSAS_POR_EXCESO:
            rechazadas = [
                i for i, r in enumerate(respuestas) if r.get("error", {}).get("code") == "RateLimit"
            ]
            if not rechazadas:
                break
            with self._turno:
                for i in rechazadas:
                    self._cupos.frenar(cubo_de(mensajes[i]), self._reloj())
            self._dormir(pausa)
            for i, respuesta in zip(rechazadas, self._enviar([mensajes[i] for i in rechazadas]), strict=True):
                respuestas[i] = respuesta
        return respuestas

    def _enviar(self, mensajes: list[dict]) -> list[dict]:
        """Si no caben en el último minuto, espera a que salgan las más antiguas."""
        cubos = [cubo_de(m) for m in mensajes]
        while True:
            with self._turno:
                espera = self._cupos.apartar(cubos, self._reloj())
            if not espera:
                return list(self._pedir_varias(mensajes))
            self._dormir(espera)

    @staticmethod
    def _velas(mercado: str, respuesta: dict) -> list[dict]:
        if "error" in respuesta:
            raise ErrorDeriv(f"{mercado}: {respuesta['error'].get('message')}")
        return [
            {"time": int(v["epoch"]), **{c: float(v[c]) for c in ("open", "high", "low", "close")}}
            for v in respuesta.get("candles", [])
        ]
