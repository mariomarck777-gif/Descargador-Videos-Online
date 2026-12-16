"""Genera docs/, la versión de muestra que publica GitHub Pages.

GitHub Pages solo sirve archivos fijos, así que la muestra enseña la página y
un ejemplo; las descargas reales necesitan el programa (app.py). Ejecuta este
archivo después de cambiar templates/ o static/.

Autor: Marck-Studios
"""
import shutil
from pathlib import Path

RAIZ = Path(__file__).parent
DOCS = RAIZ / "docs"
ZIP = "https://github.com/mariomarck777-gif/Descargador-Videos-Online/archive/refs/heads/main.zip"
DIRECCION = "https://mariomarck777-gif.github.io/Descargador-Videos-Online/"

AVISO = f"""<aside class="muestra">
  <p><b>Versión de muestra.</b> Explora la página y prueba el ejemplo. Para descargar tus propios videos, baja el programa para Windows.</p>
  <button id="ejemplo" type="button">Probar el ejemplo</button>
  <a href="{ZIP}">Bajar el programa</a>
</aside>
<main>"""

ESTILO = """
  /* Aviso de la versión de muestra */
  .muestra {
    max-width: 77rem; margin: 1.2rem auto 0; width: calc(100% - 2 * clamp(1rem, 4vw, 3.5rem));
    display: flex; flex-wrap: wrap; align-items: center; gap: .6rem; padding: .8rem 1rem;
    background: var(--butaca); border-radius: 12px;
  }
  .muestra p { flex: 1 1 24rem; margin: 0; }
  .muestra :is(button, a) { padding: .6rem 1rem; border: 0; border-radius: 8px; font-weight: 700; text-decoration: none; transition: transform .25s var(--suave); }
  .muestra button { color: #fff; background: var(--marca); }
  .muestra a { color: var(--tinta); background: var(--foco); }
  .muestra :is(button, a):hover { transform: translateY(-2px); }
</style>"""


def cambiar(texto, viejo, nuevo):
    if viejo not in texto:
        raise SystemExit(f"No se encontró en index.html: {viejo[:60]}")
    return texto.replace(viejo, nuevo)


def main():
    DOCS.mkdir(exist_ok=True)
    shutil.copytree(RAIZ / "static", DOCS / "static", dirs_exist_ok=True)
    html = (RAIZ / "templates" / "index.html").read_text(encoding="utf-8")
    html = cambiar(html, "/static/", "static/")
    html = cambiar(html, "</style>", ESTILO)
    html = cambiar(html, "<main>", AVISO)
    html = cambiar(html, "</body>", '<script src="demo.js"></script>\n</body>')
    html = cambiar(html, '<meta name="author"', f"""<meta name="description" content="Guarda videos, portadas y música. Creado por Marck-Studios.">
<meta property="og:title" content="Descargador de videos | Marck-Studios">
<meta property="og:description" content="Guarda videos, portadas y música de tus redes.">
<meta property="og:image" content="{DIRECCION}ejemplo/marck-studios.jpg">
<meta property="og:url" content="{DIRECCION}">
<meta name="author\"""")
    (DOCS / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (DOCS / ".nojekyll").touch()
    print("Muestra lista en docs/")


if __name__ == "__main__":
    main()
