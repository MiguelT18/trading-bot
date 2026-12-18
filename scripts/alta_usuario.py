"""Da de alta en Supabase a una persona aceptada en Zentora, con usuario y contraseña al azar.

Uso: python scripts/alta_usuario.py <correo-real> "<nombre completo>"

Lee SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY del archivo .env (nunca los muestra). La clave de
servicio salta las reglas de seguridad: solo se usa aquí, nunca dentro de la app (DEC-034).
Cada persona recibe un usuario y una contraseña aleatorios propios, que se muestran una sola vez.
"""

import json
import os
import secrets
import string
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
# Supabase inicia sesión con correo: cada usuario tiene uno interno derivado de él (supuesto).
DOMINIO_INTERNO = "usuarios.zentora"
VARIABLES = ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY")


def generar_usuario() -> str:
    """'e' seguido de 6 dígitos al azar, como e136928."""
    return "e" + "".join(secrets.choice(string.digits) for _ in range(6))


def generar_contrasena() -> str:
    """4 letras ASCII (mayúsculas o minúsculas), guion y 3 dígitos, como UdDX-633."""
    letras = "".join(secrets.choice(string.ascii_letters) for _ in range(4))
    digitos = "".join(secrets.choice(string.digits) for _ in range(3))
    return f"{letras}-{digitos}"


def correo_interno(usuario: str) -> str:
    return f"{usuario}@{DOMINIO_INTERNO}"


def leer_entorno(archivo: Path) -> dict[str, str]:
    """Variables de Supabase del .env, con prioridad para las del entorno del sistema."""
    valores = {}
    if archivo.is_file():
        for linea in archivo.read_text(encoding="utf-8").splitlines():
            clave, separador, valor = linea.strip().partition("=")
            if separador and clave in VARIABLES:
                valores[clave] = valor.strip().strip('"').strip("'")
    for clave in VARIABLES:
        if os.environ.get(clave):
            valores[clave] = os.environ[clave]
    faltan = [clave for clave in VARIABLES if not valores.get(clave)]
    if faltan:
        raise SystemExit(f"Faltan variables en .env: {', '.join(faltan)}. No se ha creado nada.")
    return valores


def peticion_alta(url: str, clave: str, correo: str, nombre: str, usuario: str, contrasena: str):
    """Petición a la API de administración de Supabase que crea la cuenta ya confirmada."""
    cuerpo = {
        "email": correo_interno(usuario),
        "password": contrasena,
        "email_confirm": True,
        "user_metadata": {"usuario": usuario, "nombre": nombre, "correo": correo},
    }
    return urllib.request.Request(
        url.rstrip("/") + "/auth/v1/admin/users",
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={
            "apikey": clave,
            "Authorization": f"Bearer {clave}",
            "Content-Type": "application/json",
        },
        method="POST",
    )


def dar_de_alta(correo: str, nombre: str, entorno: dict[str, str]) -> tuple[str, str]:
    usuario, contrasena = generar_usuario(), generar_contrasena()
    peticion = peticion_alta(
        entorno["SUPABASE_URL"], entorno["SUPABASE_SERVICE_ROLE_KEY"],
        correo, nombre, usuario, contrasena,
    )
    try:
        with urllib.request.urlopen(peticion, timeout=30) as respuesta:
            respuesta.read()
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", errors="replace")[:300]
        raise SystemExit(f"Supabase rechazó el alta ({error.code}): {detalle}") from None
    return usuario, contrasena


def main(argumentos: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argumentos) != 2:
        print(__doc__, file=sys.stderr)
        return 1
    correo, nombre = argumentos
    usuario, contrasena = dar_de_alta(correo, nombre, leer_entorno(RAIZ / ".env"))
    print(f"Cuenta creada para {nombre} <{correo}>.")
    print(f"Usuario: {usuario}")
    print(f"Contraseña: {contrasena}")
    print("Entrégaselos por un canal privado: no se vuelven a mostrar.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
