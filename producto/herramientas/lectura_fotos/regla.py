"""Recorte ampliado con regla de píxeles (coordenadas de la imagen ORIGINAL) para leer bordes de siluetas."""
import sys
from PIL import Image, ImageDraw
IMG = "/tmp/claude-0/-home-user-PabloRamonBenitez/6aecfee3-0e37-5370-9a32-0a87a530abec/images/"
def recorte(nombre, x0, y0, x1, y1, z, salida, paso=10):
    im = Image.open(IMG + nombre).convert("RGB").crop((x0, y0, x1, y1))
    im = im.resize((int((x1 - x0) * z), int((y1 - y0) * z)), Image.LANCZOS)
    c = Image.new("RGB", (im.width, im.height + 34), "white"); c.paste(im, (0, 34)); d = ImageDraw.Draw(c)
    for x in range((x0 // paso) * paso, x1 + 1, paso):
        X = (x - x0) * z
        if X < 0: continue
        big = x % 50 == 0
        d.line([(X, 34 - (14 if big else 6)), (X, 34)], fill=(220, 0, 0), width=1)
        if big: d.text((X + 2, 2), str(x), fill=(220, 0, 0))
        d.line([(X, 34), (X, c.height)], fill=(255, 0, 0) if big else (255, 170, 170), width=1) if big else None
    c.save(salida)
if __name__ == "__main__":
    a = sys.argv; recorte(a[1], *map(int, a[2:6]), float(a[6]), a[7])
