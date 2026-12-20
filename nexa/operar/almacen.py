"""Dónde guarda Nexa su registro, su estado, la parada, los informes y el turno: archivos locales o Supabase."""

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

from nexa.operar import parada, registro
from nexa.operar.ordenes import ErrorCuenta
from nexa.operar.seguridad import Bloqueo, leer_env

CLAVES = ("NEXA_ALMACEN", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY")
PAGINA = 1000  # Máximo de filas que devuelve la API de Supabase de una vez.


class ErrorAlmacen(ErrorCuenta):
    """No se pudo leer o escribir. Sin saber si está parado o de quién es el turno, no se abre nada."""


def abrir(raiz: Path, config: dict, enviar=None):
    valores = leer_env(raiz / ".env", CLAVES)
    tipo = valores.get("NEXA_ALMACEN", config["automatico"]["almacen"])
    if tipo == "archivo":
        return Archivo(raiz)
    if tipo != "supabase":
        raise Bloqueo(f"Almacén desconocido: «{tipo}» (archivo o supabase).")
    url, clave = valores.get("SUPABASE_URL", "").rstrip("/"), valores.get("SUPABASE_SERVICE_ROLE_KEY")
    partes = urllib.parse.urlsplit(url)
    if partes.scheme != "https" or not (partes.hostname or "").endswith(".supabase.co") or not clave:
        raise Bloqueo("Faltan SUPABASE_URL (https://….supabase.co) o SUPABASE_SERVICE_ROLE_KEY.")
    return Supabase(url, clave, raiz, enviar or _enviar_http)


class Archivo:
    """Todo en datos/ de este equipo. No tiene turno entre equipos: basta el puerto local de `operar`."""

    def __init__(self, raiz: Path):
        self.raiz = raiz

    def anotar(self, candidata: str, momento: float, tipo: str, **datos) -> None:
        registro.anotar(self.raiz, candidata, momento, tipo, **datos)

    def leer(self, candidata: str, desde: datetime | None = None) -> list[dict]:
        filas = registro.leer(self.raiz, candidata)
        return [f for f in filas if desde is None or datetime.fromisoformat(f["momento"]) >= desde]

    def _estado(self) -> Path:
        return self.raiz / "datos" / "operar" / "estado.json"

    def estado(self) -> dict:
        return json.loads(self._estado().read_text(encoding="utf-8")) if self._estado().is_file() else {}

    def guardar_estado(self, estado: dict) -> None:
        self._estado().parent.mkdir(parents=True, exist_ok=True)
        temporal = self._estado().with_suffix(".tmp")
        temporal.write_text(json.dumps(estado), encoding="utf-8")
        temporal.replace(self._estado())

    def parado(self) -> bool:
        return parada.activa(self.raiz)

    def parar(self) -> None:
        parada.activar(self.raiz)

    def reanudar(self) -> None:
        parada.reanudar(self.raiz)

    def informe(self, momento: float, texto: str) -> None:
        salida = self.raiz / "datos" / "resultados" / "automatico_semanal.md"
        salida.parent.mkdir(parents=True, exist_ok=True)
        salida.write_text(texto, encoding="utf-8")

    def tomar(self, dueno: str, segundos: int) -> bool:
        return True

    def soltar(self, dueno: str) -> None:
        pass


def _enviar_http(peticion: urllib.request.Request) -> bytes:
    with urllib.request.urlopen(peticion, timeout=15) as respuesta:
        return respuesta.read()


class Supabase:
    """Tablas de supabase/migrations/0002_operar.sql, por la API REST y con la clave de servicio."""

    def __init__(self, url: str, clave: str, raiz: Path, enviar=_enviar_http):
        self.url, self.raiz, self._http = url, raiz, enviar
        self._cabeceras = {"apikey": clave, "Content-Type": "application/json"}
        if not clave.startswith("sb_"):  # Las claves antiguas (JWT) van además como portador; las nuevas, no.
            self._cabeceras["Authorization"] = f"Bearer {clave}"
        self._copia: dict | None = None  # Estado leído; solo escribe quien tiene el turno.
        self._pendientes: list[dict] = []

    def _pedir(self, metodo: str, ruta: str, cuerpo=None, preferir: str = ""):
        cabeceras = self._cabeceras | ({"Prefer": preferir} if preferir else {})
        datos = None if cuerpo is None else json.dumps(cuerpo).encode()
        peticion = urllib.request.Request(f"{self.url}/rest/v1/{ruta}", data=datos, method=metodo, headers=cabeceras)
        try:
            respuesta = self._http(peticion)
            return json.loads(respuesta) if respuesta else None
        except urllib.error.HTTPError as error:
            raise ErrorAlmacen(f"Supabase {ruta.split('?')[0]}: HTTP {error.code}") from None
        except (OSError, ValueError) as error:
            raise ErrorAlmacen(f"Supabase {ruta.split('?')[0]}: {type(error).__name__}") from None

    def anotar(self, candidata: str, momento: float, tipo: str, **datos) -> None:
        """Nunca falla: la orden ya puede estar hecha. Lo que no se guarda se reintenta y sale por la consola."""
        self._pendientes.append({"candidata": candidata, "momento": _iso(momento), "tipo": tipo, "datos": datos})
        try:
            self._pedir("POST", "operar_registro", self._pendientes, "return=minimal")
            self._pendientes = []
        except ErrorAlmacen as error:
            print(f"{error}. Sin guardar: {json.dumps(self._pendientes[-1], ensure_ascii=False)}", flush=True)

    def leer(self, candidata: str, desde: datetime | None = None) -> list[dict]:
        filtro = {"candidata": f"eq.{candidata}", "order": "momento,id", "limit": PAGINA}
        if desde:
            filtro["momento"] = f"gte.{desde.isoformat()}"
        filas: list[dict] = []
        while True:
            pagina = self._pedir("GET", "operar_registro?" + urllib.parse.urlencode(filtro | {"offset": len(filas)}))
            filas += pagina
            if len(pagina) < PAGINA:
                return [{"momento": f["momento"], "tipo": f["tipo"], **f["datos"]} for f in filas]

    def _valor(self, clave: str):
        filas = self._pedir("GET", f"operar_estado?clave=eq.{clave}&select=valor")
        return filas[0]["valor"] if filas else None

    def _poner(self, clave: str, valor) -> None:
        self._pedir("POST", "operar_estado", {"clave": clave, "valor": valor},
                    "resolution=merge-duplicates,return=minimal")

    def estado(self) -> dict:
        if self._copia is None:
            self._copia = self._valor("estado") or {}
        return dict(self._copia)

    def guardar_estado(self, estado: dict) -> None:
        self._copia = dict(estado)
        try:
            self._poner("estado", estado)
        except ErrorAlmacen as error:
            print(f"{error}. El estado se guardará en el siguiente intento.", flush=True)

    def parado(self) -> bool:
        return self._valor("parada") is not None

    def parar(self) -> None:
        self._poner("parada", {"desde": _iso(datetime.now(UTC).timestamp())})

    def reanudar(self) -> None:
        self._pedir("DELETE", "operar_estado?clave=eq.parada")

    def informe(self, momento: float, texto: str) -> None:
        Archivo(self.raiz).informe(momento, texto)
        try:
            self._pedir("POST", "operar_informes", {"momento": _iso(momento), "texto": texto}, "return=minimal")
        except ErrorAlmacen as error:
            print(f"{error}. Informe sin guardar.", flush=True)

    def tomar(self, dueno: str, segundos: int) -> bool:
        """Toma o renueva el turno; False si lo tiene otro Nexa."""
        return self._pedir("POST", "rpc/operar_tomar_cerrojo", {"p_dueno": dueno, "p_segundos": segundos}) is True

    def soltar(self, dueno: str) -> None:
        self._pedir("DELETE", "operar_cerrojo?" + urllib.parse.urlencode({"dueno": f"eq.{dueno}"}))


def _iso(momento: float) -> str:
    return datetime.fromtimestamp(momento, UTC).isoformat(timespec="seconds")
