"""Descargador de videos: servidor local con Flask + yt-dlp.

Autor: Marck-Studios
"""
import base64
import copy
import gc
import logging
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import webbrowser
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, abort, jsonify, render_template, request, send_file
from waitress import serve
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadCancelled, DownloadError

PUERTO = 5000
HOSTS = {"localhost:5000", "127.0.0.1:5000"}  # direcciones que se atienden
LIMITES = {}  # en uso personal no hay límites; compartir.py los define
# Los videos se preparan aquí y luego el navegador los guarda en Descargas.
TEMPORAL = Path(tempfile.gettempdir()) / "descargador-videos"
VIDA_ARCHIVO = 60 * 60  # segundos que se conserva un archivo terminado
VIDA_ANALISIS = 60 * 60  # segundos que se reutiliza el análisis de una URL

VIDEOS = ("mp4", "mkv")
IMAGENES = ("jpg", "png", "webp")  # la portada del video
AUDIOS = {  # formato -> códec que usa yt-dlp
    "mp3": "mp3",
    "m4a": "m4a",
    "opus": "opus",
    "ogg": "vorbis",
    "wav": "wav",
    "flac": "flac",
}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 64 * 1024
turno = threading.Lock()
analisis_libres = threading.BoundedSemaphore(4)
trabajos = {}  # id -> estado de cada descarga
analizados = {}  # url -> (momento, información del video)


class ErrorUsuario(Exception):
    """Error cuyo mensaje se puede mostrar en la página."""


@app.errorhandler(ErrorUsuario)
def mostrar_error(e):
    return jsonify(error=str(e)), 400


@app.before_request
def solo_conocidos():
    # Evita que otras páginas web usen este servidor.
    if request.host not in HOSTS:
        abort(403)


@app.after_request
def cabeceras(respuesta):
    respuesta.headers["X-Content-Type-Options"] = "nosniff"
    respuesta.headers["X-Frame-Options"] = "DENY"
    return respuesta


def opciones_base():
    return {
        "allowed_extractors": LIMITES.get("extractores", ["default"]),
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "no_color": True,
        "noplaylist": True,
        "playlist_items": "1",
        # A igual resolución, prefiere H.264 + AAC: se reproducen en todas partes.
        "format_sort": ["res", "vcodec:h264", "acodec:aac"],
        # Acelera los sitios que entregan el video en fragmentos.
        "concurrent_fragment_downloads": 4,
    }


def primer_video(info):
    """Si la URL es una lista, devuelve solo su primer video."""
    while info and "entries" in info:
        info = next((v for v in info["entries"] if v), None)
    if not info:
        raise ErrorUsuario("No se encontró ningún video en esa URL.")
    return info


def limpiar_error(e):
    if isinstance(e, ErrorUsuario):
        return str(e)
    texto = str(e).removeprefix("ERROR: ")
    if "Unsupported URL" in texto:
        return "No se encontró un video compatible en ese enlace."
    if "unable to obtain file audio codec" in texto:
        return "Este video no tiene sonido."
    if any(p in texto.lower() for p in ("log in", "login", "logged-in", "cookies")):
        return "Esa publicación es privada o el sitio pide iniciar sesión para verla."
    if "403" in texto:
        return "El sitio rechazó la descarga (error 403). Espera un rato e inténtalo de nuevo."
    if LIMITES:
        return "No se pudo abrir ese enlace."  # sin detalles internos para visitantes
    return texto


def leer_url(datos):
    url = str(datos.get("url", "")).strip()
    if not url.startswith(("http://", "https://")):
        raise ErrorUsuario("Escribe una URL completa, que empiece con https://")
    sitios = LIMITES.get("sitios")
    if sitios:
        try:
            host = urlsplit(url).hostname or ""
        except ValueError:
            host = ""
        if not any(host == s or host.endswith(f".{s}") for s in sitios):
            raise ErrorUsuario("Aquí solo funcionan enlaces de TikTok, Facebook, Instagram, X y YouTube.")
    return url


@app.get("/favicon.ico")
def favicon():
    return app.send_static_file("favicon.ico")


@app.get("/")
def inicio():
    return render_template("index.html")


def analizar(url):
    """Obtiene los datos del video y los recuerda para no pedirlos dos veces."""
    if not analisis_libres.acquire(timeout=20):
        raise ErrorUsuario("Hay muchas búsquedas a la vez. Inténtalo en un momento.")
    try:
        with YoutubeDL(opciones_base()) as ydl:
            info = primer_video(ydl.extract_info(url, download=False))
    finally:
        analisis_libres.release()
    # Olvida el formato elegido al analizar; si no, se bajaría también con el MP3.
    info.pop("requested_formats", None)
    info.pop("requested_downloads", None)
    # TikTok ofrece también una copia con su marca de agua: se descarta siempre
    # que exista la versión limpia.
    limpios = [
        f for f in info.get("formats", [])
        if "watermark" not in (f.get("format_note") or "").lower()
    ]
    if any(f.get("vcodec") != "none" for f in limpios):
        info["formats"] = limpios
    while len(analizados) >= 10:
        analizados.pop(next(iter(analizados)), None)
    analizados[url] = (time.time(), info)
    return info


def analisis_guardado(url):
    momento, info = analizados.get(url, (0, None))
    return info if time.time() - momento < VIDA_ANALISIS else None


def peso(formato):
    return formato.get("filesize") or formato.get("filesize_approx")


@app.post("/api/info")
def info_video():
    url = leer_url(request.get_json())
    try:
        info = analisis_guardado(url) or analizar(url)
    except DownloadError as e:
        raise ErrorUsuario(limpiar_error(e))

    if info.get("is_live"):
        raise ErrorUsuario("Es una transmisión en vivo; espera a que termine.")

    # yt-dlp ordena de peor a mejor: el último de cada altura es el que se descarga.
    videos, audio = {}, None
    for f in info.get("formats", []):
        if f.get("vcodec") == "none":
            if f.get("acodec") != "none":
                audio = f
        elif f.get("height"):
            videos[f["height"]] = f

    calidades = []
    for alto in sorted(videos, reverse=True):
        f = videos[alto]
        bytes_ = peso(f)
        if bytes_ and f.get("acodec") == "none" and audio:
            bytes_ += peso(audio) or 0
        # En videos verticales, "1080p" se refiere al lado corto.
        lado = min(alto, f.get("width") or alto)
        codec = f.get("vcodec") or ""
        calidades.append({
            "altura": alto,
            "lado": lado,
            "largo": max(alto, f.get("width") or 0),
            "bytes": bytes_,
            # Windows no siempre puede reproducir H.265 sin instalar un códec.
            "h265": codec.startswith(("h265", "hev1", "hvc1", "bytevc1")),
        })

    return jsonify(
        titulo=info.get("title") or "Video",
        autor=info.get("uploader") or info.get("extractor_key") or "",
        miniatura=info.get("thumbnail"),
        duracion=info.get("duration"),
        calidades=calidades,
        # Las publicaciones de fotos de TikTok, por ejemplo, solo traen audio.
        tiene_audio=any(f.get("acodec") != "none" for f in info.get("formats", [])),
        tiene_video=any(f.get("vcodec") != "none" for f in info.get("formats", [])),
    )


def miniatura_chica(info):
    """Portada reducida para el historial; los enlaces originales caducan."""
    try:
        with YoutubeDL(opciones_base()) as ydl:
            original = ydl.urlopen(info["thumbnail"]).read(15_000_000)
        escala = "scale=320:320:force_original_aspect_ratio=decrease"
        chica = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", "pipe:", "-vf", escala,
             "-frames:v", "1", "-f", "mjpeg", "-q:v", "7", "pipe:"],
            input=original, capture_output=True, timeout=15, check=True,
        ).stdout
        return "data:image/jpeg;base64," + base64.b64encode(chica).decode()
    except Exception:
        return None  # es solo un adorno: la descarga no debe fallar por esto


def borrar_carpeta(carpeta):
    # Windows no deja borrar un archivo que siga abierto: gc.collect() cierra
    # los que dejó a medias una descarga cancelada.
    for _ in range(20):
        gc.collect()
        shutil.rmtree(carpeta, ignore_errors=True)
        if not carpeta.exists():
            return
        time.sleep(0.5)


def borrar_antiguos():
    limite = time.time() - VIDA_ARCHIVO
    for id_, t in list(trabajos.items()):
        if t.get("fin", limite) < limite:
            shutil.rmtree(TEMPORAL / id_, ignore_errors=True)
            trabajos.pop(id_, None)


def descargar(id_, url, altura, formato_final):
    trabajo = trabajos[id_]
    es_solo_audio = formato_final in AUDIOS
    es_imagen = formato_final in IMAGENES

    bajado = {}  # bytes de cada archivo: video y audio llegan por separado

    def avance(d):
        if trabajo.get("cancelar"):
            raise DownloadCancelled()
        bajado[d.get("filename")] = d.get("downloaded_bytes") or 0
        if sum(bajado.values()) > LIMITES.get("bytes", float("inf")):
            raise ErrorUsuario("El archivo es demasiado grande. Elige una calidad menor.")
        if d["status"] != "downloading":
            return
        formato_actual = d.get("info_dict", {})
        if "format_id" not in formato_actual:
            return  # aviso de un fragmento suelto, no del archivo completo
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        es_audio = formato_actual.get("vcodec") == "none"
        trabajo["fase"] = "Descargando audio" if es_audio else "Descargando video"
        trabajo["velocidad"] = d.get("speed")
        trabajo["porcentaje"] = (
            min(100, round(d.get("downloaded_bytes", 0) * 100 / total)) if total else None
        )

    def procesando(d):
        if d["status"] == "started":
            fase = f"Preparando {formato_final.upper()}"
            trabajo.update(fase=fase, porcentaje=None, velocidad=None)

    if es_solo_audio:
        # En TikTok, "ba" es la canción original; "b" conserva las voces del video.
        formato = "b/ba" if "tiktok.com" in url else "ba/b"
    elif es_imagen:
        formato = "b/bv*/ba"
    elif altura:
        h = f"[height={altura}]"
        formato = f"bv*{h}+ba/b{h}/bv*{h}"
    else:
        formato = "bv*+ba/b/bv*"

    nombre = "%(title).120B.%(ext)s" if es_solo_audio or es_imagen else "%(title).120B [%(height|video)s].%(ext)s"
    opciones = opciones_base() | {
        "format": formato,
        "merge_output_format": formato_final if formato_final in VIDEOS else None,
        "outtmpl": str(TEMPORAL / id_ / nombre),
        "windowsfilenames": True,
        "progress_hooks": [avance],
        "postprocessor_hooks": [procesando],
    }
    if es_solo_audio:
        opciones["postprocessors"] = [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": AUDIOS[formato_final],
                "preferredquality": "192",
            },
            {"key": "FFmpegMetadata"},  # título y autor dentro del archivo
        ]
    elif es_imagen:
        opciones |= {
            "skip_download": True,
            "writethumbnail": True,
            "postprocessors": [{
                "key": "FFmpegThumbnailsConvertor",
                "format": formato_final,
                "when": "before_dl",
            }],
        }
    elif formato_final == "mkv":
        opciones["postprocessors"] = [{"key": "FFmpegVideoRemuxer", "preferedformat": "mkv"}]

    def bajar(info):
        if info.get("is_live"):
            raise ErrorUsuario("Es una transmisión en vivo; espera a que termine.")
        if (info.get("duration") or 0) > LIMITES.get("segundos", float("inf")):
            raise ErrorUsuario("El video dura demasiado para descargarlo desde el enlace compartido.")
        with YoutubeDL(opciones) as ydl:
            return ydl.process_ie_result(copy.deepcopy(info), download=True)

    try:
        guardado = analisis_guardado(url)
        try:
            info = bajar(guardado or analizar(url))
        except DownloadError:
            if not guardado:
                raise
            # Los enlaces guardados pudieron caducar: se analiza de nuevo una vez.
            trabajo.update(fase="Reintentando", porcentaje=None, velocidad=None)
            info = bajar(analizar(url))
        if es_imagen:
            archivo = next(iter((TEMPORAL / id_).glob(f"*.{formato_final}")), None)
            if not archivo:
                raise ErrorUsuario("Esta publicación no tiene una imagen de portada.")
        else:
            archivo = Path(info["requested_downloads"][0]["filepath"])
        trabajo.update(
            estado="listo",
            archivo=str(archivo),
            nombre=archivo.name,
            bytes=archivo.stat().st_size,
            mini=miniatura_chica(info),
        )
    except DownloadCancelled:
        trabajo.update(estado="cancelado")
    except (DownloadError, ErrorUsuario) as e:
        trabajo.update(estado="error", error=limpiar_error(e))
    except Exception:
        app.logger.exception("Falló la descarga")
        trabajo.update(estado="error", error="Ocurrió un error inesperado.")
    finally:
        trabajo["fin"] = time.time()
        if trabajo["estado"] != "listo":
            borrar_carpeta(TEMPORAL / id_)


@app.post("/api/descargar")
def iniciar_descarga():
    datos = request.get_json()
    url = leer_url(datos)
    altura = datos.get("altura")
    if altura is not None and type(altura) is not int:
        raise ErrorUsuario("La calidad no es válida.")

    formato = datos.get("formato", "mp4")
    if formato not in (*VIDEOS, *AUDIOS, *IMAGENES):
        raise ErrorUsuario("Ese formato no está disponible.")

    borrar_antiguos()
    id_ = uuid.uuid4().hex
    with turno:
        estados = list(trabajos.values())
        if sum(t["estado"] == "activo" for t in estados) >= LIMITES.get("activas", float("inf")):
            raise ErrorUsuario("Hay varias descargas en curso. Espera a que termine alguna.")
        if sum(t.get("bytes", 0) for t in estados) > LIMITES.get("disco", float("inf")):
            raise ErrorUsuario("Se descargó mucho en poco tiempo. Inténtalo en media hora.")
        trabajos[id_] = {"estado": "activo", "fase": "Preparando", "porcentaje": None}
    threading.Thread(target=descargar, args=(id_, url, altura, formato), daemon=True).start()
    return jsonify(id=id_)


@app.get("/api/progreso/<id_>")
def progreso(id_):
    trabajo = trabajos.get(id_) or abort(404)
    return jsonify({k: v for k, v in trabajo.items() if k not in ("archivo", "fin")})


@app.post("/api/cancelar/<id_>")
def cancelar(id_):
    trabajo = trabajos.get(id_) or abort(404)
    trabajo["cancelar"] = True
    return jsonify(ok=True)


@app.get("/api/archivo/<id_>")
def archivo(id_):
    trabajo = trabajos.get(id_)
    if not trabajo or trabajo["estado"] != "listo":
        abort(404)
    return send_file(trabajo["archivo"], as_attachment=True)


def ya_abierto():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PUERTO)) == 0


def main():
    direccion = f"http://127.0.0.1:{PUERTO}"
    abrir = "--abrir" in sys.argv
    if ya_abierto():
        print(f"El puerto {PUERTO} ya está en uso; quizá el descargador ya está abierto.")
        if abrir:
            webbrowser.open(direccion)
        return

    if not shutil.which("ffmpeg"):
        print("AVISO: falta FFmpeg. Ejecuta Instalar.bat y vuelve a abrir el programa.")
    shutil.rmtree(TEMPORAL, ignore_errors=True)  # restos de la sesión anterior
    logging.getLogger("waitress").setLevel(logging.ERROR)

    print(f"Descargador abierto en {direccion}")
    print("Deja esta ventana abierta mientras lo uses. Ciérrala para apagarlo.")
    if abrir:
        threading.Timer(1, webbrowser.open, [direccion]).start()
    serve(app, host="127.0.0.1", port=PUERTO, threads=16)


if __name__ == "__main__":
    main()
