"""Comparte el descargador con un enlace temporal de Cloudflare.

Quien entra por el enlace necesita la clave, y el programa aplica límites para
proteger esta computadora y su red.

Autor: Marck-Studios
"""
import hmac
import ipaddress
import re
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path

import waitress
from flask import jsonify, render_template, request, session

import app as nucleo

MB = 1024 * 1024
LETRAS = "abcdefghjkmnpqrstuvwxyz23456789"  # sin caracteres que se confundan
CLAVE = "-".join("".join(secrets.choice(LETRAS) for _ in range(4)) for _ in range(3))

nucleo.PUERTO = 5001  # distinto al de Iniciar.bat: pueden estar abiertos a la vez
nucleo.TEMPORAL = nucleo.TEMPORAL.with_name("descargador-videos-compartido")
nucleo.HOSTS = {"localhost:5001", "127.0.0.1:5001"}
nucleo.VIDA_ARCHIVO = 30 * 60
nucleo.LIMITES = {
    "activas": 3,  # descargas al mismo tiempo, entre todos
    "bytes": 600 * MB,  # por descarga
    "disco": 5000 * MB,  # archivos guardados a la vez
    "segundos": 60 * 60,  # duración del video
    "sitios": (
        "youtube.com", "youtu.be", "tiktok.com", "facebook.com", "fb.watch",
        "instagram.com", "x.com", "twitter.com",
    ),
    "extractores": ["youtube.*", "tiktok.*", "vm.tiktok", "facebook.*", "instagram.*", "twitter.*"],
}

servidor = nucleo.app
LOCALES = frozenset(nucleo.HOSTS)
servidor.secret_key = secrets.token_bytes(32)
servidor.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)


@servidor.before_request
def pedir_clave():
    desde_esta_pc = request.host in LOCALES and "Cf-Connecting-Ip" not in request.headers
    if desde_esta_pc or session.get("dentro"):
        return None
    if request.endpoint in ("static", "favicon", "entrar"):
        return None
    if request.path.startswith("/api/"):
        return jsonify(error="Tu acceso terminó. Vuelve a abrir el enlace con la clave."), 401
    return render_template("clave.html"), 401


@servidor.post("/entrar")
def entrar():
    clave = str(request.get_json().get("clave", "")).strip().lower()
    if not hmac.compare_digest(clave.encode(), CLAVE.encode()):
        return jsonify(error="Esa clave no es correcta."), 403
    session["dentro"] = True
    return jsonify(ok=True)


@servidor.after_request
def no_indexar(respuesta):
    respuesta.headers["X-Robots-Tag"] = "noindex, nofollow"
    return respuesta


def proteger_red():
    """Impide que un enlace haga que el programa visite la red de casa."""
    conectar = socket.socket.connect

    def conectar_seguro(self, destino):
        if self.family in (socket.AF_INET, socket.AF_INET6):
            ip = ipaddress.ip_address(destino[0].split("%")[0])
            ip = getattr(ip, "ipv4_mapped", None) or ip
            if not ip.is_global or ip.is_multicast:
                raise PermissionError("Destino no permitido")
        return conectar(self, destino)

    socket.socket.connect = conectar_seguro


def buscar_cloudflared():
    carpetas = (r"C:\Program Files (x86)\cloudflared", r"C:\Program Files\cloudflared")
    return shutil.which("cloudflared") or next(
        (str(p) for c in carpetas if (p := Path(c) / "cloudflared.exe").exists()), None)


def abrir_tunel(programa):
    """Devuelve el proceso y la dirección pública cuando ya está conectada."""
    tunel = subprocess.Popen(
        [programa, "tunnel", "--no-autoupdate", "--url", f"http://127.0.0.1:{nucleo.PUERTO}"],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
    )
    direccion, conectado, listo = [], [], threading.Event()

    def leer():
        for linea in tunel.stderr:
            if not direccion and (m := re.search(r"https://(?!api\.)[a-z0-9-]+\.trycloudflare\.com", linea)):
                direccion.append(m[0])
            if "Registered tunnel connection" in linea:
                conectado.append(True)
            if direccion and conectado:
                listo.set()
        listo.set()  # el proceso terminó

    threading.Thread(target=leer, daemon=True).start()
    listo.wait(60)
    if tunel.poll() is not None or not (direccion and conectado):
        tunel.terminate()
        return None, None
    return tunel, direccion[0]


def main():
    programa = buscar_cloudflared()
    if not programa:
        sys.exit("Falta cloudflared. Abre Compartir.bat para instalarlo.")
    if not shutil.which("ffmpeg"):
        sys.exit("Falta FFmpeg. Ejecuta Instalar.bat primero.")
    if nucleo.ya_abierto():
        sys.exit("El descargador ya se está compartiendo en otra ventana.")
    shutil.rmtree(nucleo.TEMPORAL, ignore_errors=True)

    web = waitress.create_server(servidor, host="127.0.0.1", port=nucleo.PUERTO, threads=16)
    proteger_red()
    threading.Thread(target=web.run, daemon=True).start()

    print("Creando el enlace...", flush=True)
    tunel, direccion = abrir_tunel(programa)
    if not tunel:
        sys.exit("No se pudo crear el enlace. Revisa tu internet e inténtalo otra vez.")
    nucleo.HOSTS.add(direccion.removeprefix("https://"))

    enlace = f"{direccion}/#{CLAVE}"
    copiado = subprocess.run(["clip"], input=enlace, text=True, check=False).returncode == 0
    print(f"""
  Enlace para tus compañeros{' (ya está copiado, solo pégalo)' if copiado else ''}:

    {enlace}

  El enlace incluye la clave: {CLAVE}
  Cualquiera que lo tenga puede entrar. Compártelo solo con tu grupo.

  Deja esta ventana abierta y la computadora encendida.
  Para dejar de compartir, cierra esta ventana. La próxima vez el enlace será otro.
""", flush=True)
    if "--abrir" in sys.argv:
        webbrowser.open(f"http://127.0.0.1:{nucleo.PUERTO}")
    try:
        while tunel.poll() is None:
            try:
                tunel.wait(1)
            except subprocess.TimeoutExpired:
                pass
        print("El enlace se cerró.")
    except KeyboardInterrupt:
        print("Se dejó de compartir.")
    finally:
        tunel.terminate()
        shutil.rmtree(nucleo.TEMPORAL, ignore_errors=True)


if __name__ == "__main__":
    main()
