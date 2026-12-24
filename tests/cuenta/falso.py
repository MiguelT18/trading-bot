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
        self.tablas = {"chats": [], "operaciones": []}
        self.pedidas, self.fallar, self.duracion, self.refrescos = [], None, 3600, 0

    def _error(self, peticion, codigo):
        raise urllib.error.HTTPError(peticion.full_url, codigo, "no", {}, None)

    def _sesion(self, usuario):
        return json.dumps({
            "access_token": f"tk-{usuario}", "refresh_token": f"rf-{usuario}", "expires_in": self.duracion,
            "user": {"user_metadata": {"nombre": f"Persona {usuario}"}},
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
            if USUARIOS.get(usuario) != cuerpo["password"]:
                self._error(peticion, 400)
            return self._sesion(usuario)
        if partes.path == "/auth/v1/logout":
            return b""
        dueno = (peticion.get_header("Authorization") or "").removeprefix("Bearer tk-")
        if dueno not in USUARIOS:
            self._error(peticion, 401)
        tabla = self.tablas[partes.path.rsplit("/", 1)[1]]
        propias = [f for f in tabla if f["usuario"] == dueno and self._cumple(f, filtros)]
        metodo = peticion.get_method()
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

    @staticmethod
    def _cumple(fila, filtros):
        identificador = filtros.get("id", "")
        if identificador.startswith("in."):
            return fila["id"] in identificador[4:-1].split(",")
        return not identificador.startswith("eq.") or fila["id"] == identificador[3:]
