/* Muestra para GitHub Pages: reemplaza al servidor, que aquí no existe.
   El ejemplo usa archivos reales de la carpeta ejemplo/. */
const EJEMPLO = "https://marck-studios.example/presentacion";
const entregas = {};

async function datosPublicos(url) {
  const host = new URL(url).hostname.replace(/^(www|m)\./, "");
  const servicio = { "youtube.com": "www.youtube.com/oembed?format=json&", "youtu.be": "www.youtube.com/oembed?format=json&" }[host];
  if (!servicio) return null;
  try {
    const r = await fetch(`https://${servicio}url=${encodeURIComponent(url)}`);
    return r.ok ? await r.json() : null;
  } catch {
    return null;
  }
}

api = async (ruta, datos) => {
  if (ruta === "/api/info") {
    if (datos.url === EJEMPLO) {
      return {
        titulo: "Marck-Studios: presentación", autor: "Ejemplo", duracion: 5, miniatura: "ejemplo/marck-studios.jpg",
        calidades: [{ altura: 720, lado: 720, largo: 1280, bytes: 361895, h265: false }],
        tiene_video: true, tiene_audio: true,
      };
    }
    const d = await datosPublicos(datos.url);
    if (!d?.title) throw new Error("Esta muestra no puede abrir ese enlace. Prueba el ejemplo o baja el programa.");
    return { titulo: d.title, autor: d.author_name, duracion: null, miniatura: d.thumbnail_url, calidades: [], tiene_video: true, tiene_audio: true };
  }
  if (ruta === "/api/descargar") {
    if (datos.url !== EJEMPLO) throw new Error("La muestra no descarga de las redes. Baja el programa para guardar este video.");
    const id = crypto.randomUUID();
    const r = await fetch(`ejemplo/marck-studios.${datos.formato}`);
    if (!r.ok) throw new Error("No se pudo abrir el ejemplo. Revisa tu conexión.");
    entregas[id] = { archivo: await r.blob(), formato: datos.formato, inicio: performance.now() };
    return { id };
  }
  const [, , accion, id] = ruta.split("/");
  const e = entregas[id];
  if (accion === "cancelar") return (e.cancelado = true, { ok: true });
  if (e.cancelado) return { estado: "cancelado" };
  return {
    estado: "listo", nombre: `marck-studios.${e.formato}`, bytes: e.archivo.size,
    mini: "ejemplo/marck-studios.jpg", enlace: URL.createObjectURL(e.archivo),
  };
};

document.getElementById("ejemplo").addEventListener("click", () => {
  document.getElementById("url").value = EJEMPLO;
  document.getElementById("buscar").requestSubmit();
  document.getElementById("cine").scrollIntoView({ block: "nearest", behavior: "smooth" });
});
