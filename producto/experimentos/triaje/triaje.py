"""Triaje de fotos sin entrenar (CLIP ViT-B/32, zero-shot): fachada / aérea / detalle / maqueta-render / mapa-satélite / plano-dibujo / irrelevante.
Uso: python triaje.py foto1.jpg foto2.png ...  → JSON con la clase y las probabilidades. Textos fijados antes de evaluar."""
import sys, json, glob, os, numpy as np, torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor
torch.set_num_threads(4)
CLASES = {
    "fachada": ["a photo of a building facade taken from the street", "a street-level photo of a building"],
    "aerea": ["an aerial photo of a building taken from above", "a photo of a building seen from a high viewpoint or drone"],
    "detalle": ["a close-up detail photo of part of a building", "a cropped close-up of a wall, windows or balconies"],
    "maqueta_render": ["a photo of an architectural scale model", "a grey 3D computer rendering of a building"],
    "mapa_satelite": ["a satellite map screenshot", "a top-down satellite image of a city block with map labels"],
    "plano_dibujo": ["an architectural drawing, plan or sketch", "a technical diagram with lines and dimensions"],
    "irrelevante": ["a photo of people, cars or objects with no building", "a photo unrelated to architecture"]}
_M = {}


def _vec(o):
    """Compatibilidad: según la versión de transformers, get_*_features devuelve el tensor o un objeto con pooler_output."""
    return o if torch.is_tensor(o) else o.pooler_output


def _modelo():
    if not _M:
        r = glob.glob("/root/.cache/huggingface/hub/models--openai--clip-vit-base-patch32/snapshots/*")[0]
        m = CLIPModel.from_pretrained(r).eval(); p = CLIPProcessor.from_pretrained(r)
        txt = [t for v in CLASES.values() for t in v]
        with torch.no_grad():
            e = _vec(m.get_text_features(**p(text=txt, return_tensors="pt", padding=True))); e = e / e.norm(dim=-1, keepdim=True)
        _M.update(m=m, p=p, e=e)
    return _M


def clasifica(img):
    M = _modelo()
    with torch.no_grad():
        f = _vec(M["m"].get_image_features(**M["p"](images=img.convert("RGB"), return_tensors="pt"))); f = f / f.norm(dim=-1, keepdim=True)
    s = (100 * f @ M["e"].T)[0]; k = 0; por_clase = {}
    for c, v in CLASES.items(): por_clase[c] = float(s[k:k + len(v)].max()); k += len(v)
    lg = torch.tensor(list(por_clase.values())); pr = lg.softmax(0).numpy()
    cl = list(por_clase)[int(pr.argmax())]
    return dict(clase=cl, prob=round(float(pr.max()), 3), probs={c: round(float(x), 3) for c, x in zip(por_clase, pr)})


if __name__ == "__main__":
    print(json.dumps({os.path.basename(f): clasifica(Image.open(f)) for f in sys.argv[1:]}, ensure_ascii=False, indent=1))
