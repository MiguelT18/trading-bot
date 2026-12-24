"""Un Supabase de mentira, en memoria, con las reglas por fila: cada token solo ve lo de su usuario."""

import json
import urllib.error
import urllib.parse
import uuid

CLAVE_PUBLICA = "sb_publishable_prueba"
URL = "https://prueba.supabase.co"
USUARIOS = {"e000001": "Abcd-111", "e000002": "Efgh-222"}


class Falso:
    def __init__(self):
        self.tablas = {"chats": [], "operaciones": [], "perfiles": []}
        self.usuarios, self.nombres, self.sin_migracion = dict(USUARIOS), {}, False
        self.pedidas, self.fallar, self.duracion, self.refrescos = [], None, 3600, 0
        self.ids = {u: f"id-{u}" for u in USUARIOS}  # No cambia aunque cambie el usuario.

    def _error(self, peticion, codigo):
        raise urllib.error.HTTPError(peticion.full_url, codigo, "no", {}, None)

    def _sesion(self, usuario):
        return json.dumps({
            "access_token": f"tk-{usuario}", "refresh_token": f"rf-{usuario}", "expires_in": self.duracion,
            "user": {"id": self.ids.get(usuario, f"id-{usuario}"), "user_metadata": {"nombre": self.nombres.get(usuario, f"Persona {usuario}")}},
        }).encode()

    def __call__(self, peticion):
        partes = urllib.parse.urlsplit(peticion.full_url)
        filtros = dict(urllib.parse.parse_qsl(partes.query))
        cuerpo = json.loads(peticion.data) if peticion.data else None
        self.pedidas.append((peticion.get_method(), partes.path, dict(peticion.header_items())))
        if self.fallar:
            raise self.fallar
        if partes.path == "/auth/v1/token":
            if filtros["grant_type"] == "refresh_token":
                self.refrescos += 1
                return self._sesion(cuerpo["refresh_token"].removeprefix("rf-"))
            usuario = cuerpo["email"].split("@")[0]
            if self.usuarios.get(usuario) != cuerpo["password"]:
                self._error(peticion, 400)
            return self._sesion(usuario)
        if partes.path == "/auth/v1/logout":
            return b""
        dueno = (peticion.get_header("Authorization") or "").removeprefix("Bearer tk-")
        if dueno not in self.usuarios:
            self._error(peticion, 401)
        if partes.path == "/auth/v1/user":
            if "password" in cuerpo:
                self.usuarios[dueno] = cuerpo["password"]
            self.nombres.update({dueno: cuerpo["data"]["nombre"]} if "data" in cuerpo else {})
            return b"{}"
        if self.sin_migracion and partes.path.rsplit("/", 1)[1] in ("perfiles", "cambiar_usuario"):
            self._error(peticion, 404)
        if partes.path == "/rest/v1/rpc/cambiar_usuario":
            return self._renombrar(peticion, dueno, cuerpo["nuevo"])
        tabla = self.tablas[partes.path.rsplit("/", 1)[1]]
        propias = [f for f in tabla if f["usuario"] == dueno and self._cumple(f, filtros)]
        metodo = peticion.get_method()
        if metodo == "POST" and partes.path.endswith("perfiles"):  # Una fila por persona: se cambia.
            tabla[:] = [f for f in tabla if f["usuario"] != dueno] + [{"usuario": dueno, **cuerpo}]
            return b""
        if metodo == "POST":
            vacias = {"salida": None, "cerrada": None, "resultado_r": None} if "lote" in cuerpo else {}  # Como Postgres.
            tabla.append({**vacias, "id": str(uuid.uuid4()), "usuario": dueno, "creada": "2026-12-23T00:00:00+00:00",
                          "momento": f"2026-12-23T00:00:{len(tabla):02d}+00:00", **cuerpo})
            return b""
        if metodo == "PATCH":
            for fila in propias:
                fila.update(cuerpo)
            return json.dumps(propias).encode()
        if metodo == "DELETE":
            tabla[:] = [f for f in tabla if f not in propias]
            return b""
        return json.dumps(propias).encode()

    def _renombrar(self, peticion, dueno, nuevo):
        if nuevo != dueno and nuevo in self.usuarios:
            self._error(peticion, 409)
        self.usuarios[nuevo] = self.usuarios.pop(dueno)
        self.ids[nuevo] = self.ids.pop(dueno)
        self.nombres[nuevo] = self.nombres.pop(dueno, f"Persona {dueno}")
        for filas in self.tablas.values():  # En Supabase las filas cuelgan del identificador, que no cambia.
            for fila in filas:
                fila["usuario"] = nuevo if fila["usuario"] == dueno else fila["usuario"]
        return b""

    @staticmethod
    def _cumple(fila, filtros):
        identificador = filtros.get("id", "")
        if identificador.startswith("in."):
            return fila["id"] in identificador[4:-1].split(",")
        return not identificador.startswith("eq.") or fila["id"] == identificador[3:]
