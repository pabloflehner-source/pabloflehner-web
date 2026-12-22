#!/usr/bin/env python3
"""Arma la versión para publicar (carpeta docs/) a partir de pablo-flehner.html.

pablo-flehner.html es el único archivo que se edita: lleva las fotos adentro.
Este script saca cada foto a un archivo aparte, para que la página abra rápido,
y agrega lo que necesita el sitio en vivo (dominio, ícono, vista al compartir).

Uso:  python3 publicar.py      (necesita Pillow: pip install pillow)
"""
import base64
import hashlib
import io
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

DOMINIO = "pabloflehner.com"
RAIZ = Path(__file__).parent
SALIDA = RAIZ / "docs"
IMG = SALIDA / "img"
TITULO = "Pablo Flehner · Dramaturgo y director"
DESCRIPCION = "Dramaturgo y director argentino radicado en Bogotá. Obras de teatro, cine y cursos."


def reemplazar(html, viejo, nuevo):
    if html.count(viejo) != 1:
        raise SystemExit(f"Se esperaba una sola vez en la página: {viejo!r}")
    return html.replace(viejo, nuevo)


def main():
    html = (RAIZ / "pablo-flehner.html").read_text(encoding="utf-8")
    shutil.rmtree(SALIDA, ignore_errors=True)
    IMG.mkdir(parents=True)

    def sacar_foto(m):
        datos = base64.b64decode(m[2])
        # El nombre sale del contenido: si cambia la foto, cambia el nombre
        # y nadie sigue viendo la versión vieja guardada en su navegador.
        nombre = hashlib.sha256(datos).hexdigest()[:12] + ".webp"
        if not (IMG / nombre).exists():
            foto = Image.open(io.BytesIO(datos)).convert("RGB")
            foto.save(IMG / nombre, "WEBP", quality=82, method=6)
        return "img/" + nombre

    html = re.sub(r"data:image/(jpeg|png|webp);base64,([A-Za-z0-9+/=]+)", sacar_foto, html)

    # Foto de portada: la obra marcada con enPortada
    obra = html[html.index("enPortada: true"):]
    portada = re.search(r'\n\s*imagen: "(img/[^"]+)"', obra)[1]

    # Imagen para WhatsApp y redes (1200 x 630, en JPG)
    foto = Image.open(SALIDA / portada).convert("RGB")
    alto = round(foto.width * 630 / 1200)
    arriba = max(0, (foto.height - alto) // 2)
    foto.crop((0, arriba, foto.width, arriba + alto)).resize((1200, 630)).save(
        SALIDA / "compartir.jpg", quality=85)

    # Ícono de la pestaña: cuadrado rojo de la web con una P blanca
    (SALIDA / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><path fill="#e63a2e" d="M0 0h64v64H0z"/>'
        '<path fill="#fff" fill-rule="evenodd" d="M18 12h17a13 13 0 0 1 0 26h-7v14H18zM28 21v8h6a4 4 0 0 0 0-8z"/></svg>\n',
        encoding="utf-8")
    icono = Image.new("RGB", (640, 640), "#e63a2e")
    lapiz = ImageDraw.Draw(icono)
    lapiz.rounded_rectangle((180, 120, 480, 380), 120, fill="white", corners=(False, True, True, False))
    lapiz.rectangle((180, 120, 280, 520), fill="white")
    lapiz.rounded_rectangle((280, 210, 390, 290), 35, fill="#e63a2e", corners=(False, True, True, False))
    icono.resize((180, 180), Image.LANCZOS).save(SALIDA / "apple-touch-icon.png")

    url = f"https://{DOMINIO}/"
    html = reemplazar(html, "</title>", f"""</title>
<link rel="canonical" href="{url}">
<link rel="icon" href="favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="preload" as="image" href="{portada}" fetchpriority="high">
<meta property="og:type" content="website">
<meta property="og:locale" content="es_AR">
<meta property="og:url" content="{url}">
<meta property="og:title" content="{TITULO}">
<meta property="og:description" content="{DESCRIPCION}">
<meta property="og:image" content="{url}compartir.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">""")

    # Los afiches de la grilla se cargan recién cuando la persona baja
    html = reemplazar(html, '<img src="${esc(tileImg(o))}"', '<img loading="lazy" src="${esc(tileImg(o))}"')

    (SALIDA / "index.html").write_text(html, encoding="utf-8")
    (SALIDA / "CNAME").write_text(DOMINIO + "\n")
    (SALIDA / ".nojekyll").write_text("")
    (SALIDA / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {url}sitemap.xml\n")
    (SALIDA / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"<url><loc>{url}</loc></url></urlset>\n")


if __name__ == "__main__":
    main()
