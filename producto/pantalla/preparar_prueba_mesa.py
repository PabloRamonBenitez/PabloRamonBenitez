"""Prepara lo que necesita prueba_mesa.js: la carpeta _prueba_mesa/ con la Mesa, imágenes inventadas (nunca fotos de terceros), la lista de
edificios y la librería 3D (three 0.128.0, de npm).
Uso (desde producto/):  python3 pantalla/preparar_prueba_mesa.py && node pantalla/prueba_mesa.js DIR_CAPTURAS
Hace falta Node con Playwright. Son 69 comprobaciones en un navegador, con ratón y con pantalla táctil; unos 2 minutos."""
import json, os, random, shutil, subprocess, tarfile, tempfile
from PIL import Image, ImageDraw

AQUI = os.path.dirname(os.path.abspath(__file__))
SITIO = os.path.join(AQUI, "_prueba_mesa")
MESA = os.path.join(AQUI, "mesa_del_edificio.html")


def imagen(ruta, w, h, semilla):
    """Una imagen cualquiera, con rectángulos y una rejilla, para que haya algo que dibujar encima."""
    r = random.Random(semilla); im = Image.new("RGB", (w, h), tuple(r.randint(40, 200) for _ in range(3))); d = ImageDraw.Draw(im)
    for _ in range(14):
        x0, y0 = r.randint(0, w - 60), r.randint(0, h - 60)
        d.rectangle([x0, y0, x0 + r.randint(40, w // 3), y0 + r.randint(40, h // 3)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    for x in range(0, w, 100): d.line([x, 0, x, h], fill=(255, 255, 255), width=1)
    os.makedirs(os.path.dirname(ruta), exist_ok=True); im.save(ruta)


def main():
    sitio = os.path.join(SITIO, "site"); shutil.rmtree(sitio, ignore_errors=True); os.makedirs(sitio)
    pagina = open(MESA, encoding="utf-8").read()
    open(os.path.join(sitio, "index.html"), "w", encoding="utf-8").write(
        '<!doctype html><html><head><meta charset=utf8><meta name=viewport content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<style>:root{color-scheme:light}body{margin:0}img{max-width:100%}[hidden]{display:none!important}</style></head><body>' + pagina + '</body></html>')
    cre = [f"g/crematorio/f{i:02d}.jpg" for i in range(1, 23)]
    ins = ["g/instituto/alzado_principal.png", "g/instituto/inst5.jpg", "g/instituto/inst10.jpg", "g/instituto/aerea_epoca.jpg"]
    for i, rel in enumerate(cre + ins): imagen(os.path.join(sitio, rel), 2000 if "alzado" in rel else 1200, 900 if "alzado" in rel else 800, i)
    for i, n in enumerate(("crematorio", "instituto")): imagen(os.path.join(sitio, f"sat/{n}.jpg"), 1024, 1024, 100 + i)
    json.dump({"edificios": [
        {"id": "crematorio", "nombre": "Crematorio", "planta": "sat/crematorio.jpg", "atribucion": "imagen inventada", "m_px": 0.19, "fotos": cre},
        {"id": "instituto", "nombre": "Instituto", "planta": "sat/instituto.jpg", "atribucion": "imagen inventada", "m_px": 0.19, "fotos": ins}]},
        open(os.path.join(sitio, "edificios.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    vendor = os.path.join(SITIO, "vendor"); os.makedirs(vendor, exist_ok=True)
    if not all(os.path.exists(os.path.join(vendor, f)) for f in ("three.min.js", "OrbitControls.js")):
        tmp = tempfile.mkdtemp()
        subprocess.run(["npm", "pack", "three@0.128.0", "--silent"], cwd=tmp, check=True, capture_output=True)
        with tarfile.open(os.path.join(tmp, "three-0.128.0.tgz")) as t:
            for n, destino in (("package/build/three.min.js", "three.min.js"), ("package/examples/js/controls/OrbitControls.js", "OrbitControls.js")):
                open(os.path.join(vendor, destino), "wb").write(t.extractfile(n).read())
        shutil.rmtree(tmp, ignore_errors=True)
    print("listo:", SITIO)


if __name__ == "__main__":
    main()
