<img src="static/logo.webp" alt="Logo de Mario Marck" width="220">

# Descargador de videos

Creado por **Marck-Studios**.

**[Ver la página](https://mariomarck777-gif.github.io/Descargador-Videos-Online/)** (versión de muestra: enseña el diseño
y un ejemplo; para descargar tus videos necesitas el programa).

Página web local para guardar videos, portadas y música de TikTok, Facebook,
Instagram, X, YouTube y otros sitios.

- Video: MP4 y MKV
- Imagen: portada del video en JPG, PNG o WEBP
- Audio: MP3, M4A, OPUS, OGG, WAV y FLAC
- Calidad: hasta 2K, 4K u 8K, si el video original la ofrece
- TikTok sin la marca de agua, cuando el sitio ofrece la versión limpia
- Historial con Video, Imagen y Música; cada elemento se puede eliminar
- Bienvenida con tu nombre y tu imagen, que se guardan solo en tu navegador
- Música original (electrónica, rock y pop) generada por la propia página

## Probarlo en Windows

1. [Descarga el ZIP](https://github.com/mariomarck777-gif/Descargador-Videos-Online/archive/refs/heads/main.zip)
   y descomprime la carpeta.
2. Doble clic en `Instalar.bat` (solo la primera vez). Instala Python, FFmpeg
   y Deno si faltan, además de las librerías.
3. Doble clic en `Iniciar.bat`. La página se abre en el navegador.

Si Windows muestra un aviso, es porque los archivos vienen de internet y no
están firmados. Puedes abrir los `.bat` con el Bloc de notas para ver qué hacen.

## Probarlo en Mac o Linux

Necesitas Python 3.10 o posterior, FFmpeg y Deno.

```bash
python3 -m pip install -r requirements.txt
python3 app.py --abrir
```

## Compartirlo desde tu computadora

`Compartir.bat` crea un enlace temporal con clave para que otras personas usen
el programa mientras tu computadora esté encendida. La velocidad depende de la
subida de tu internet. Comparte el enlace solo con gente de confianza.

## Actualizar la página de muestra

Después de cambiar `templates/` o `static/`, ejecuta `python crear_demo.py` y sube
los cambios.

## Si deja de descargar

Ejecuta `Actualizar.bat`. Los sitios cambian seguido y yt-dlp se actualiza para
seguirles el paso.

## Límites

- Las publicaciones privadas, o las que piden iniciar sesión, no se pueden descargar.
- Si el autor grabó un logo o texto dentro del video, no se borra.
- El historial se guarda en el navegador. Eliminar algo ahí no borra el archivo
  de la carpeta Descargas.

## Uso responsable

Descarga solo videos tuyos, con licencia libre o con permiso del autor.

Hecho con [Flask](https://flask.palletsprojects.com/) y
[yt-dlp](https://github.com/yt-dlp/yt-dlp).
