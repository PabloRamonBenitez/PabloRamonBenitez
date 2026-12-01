"""Evalúa una ejecución del buscador contra las 46 fotos del Salut reunidas a mano (miniaturas de maqueta_salut/fotos_F*.png).
Uso: python evaluar_salut.py SALIDA_DEL_AGENTE   → escribe SALIDA/evaluacion.json y SALIDA/lamina_eval.jpg (fuera del repo).
Coincidencia: similitud coseno CLIP (imagen) > 0,9 entre la miniatura F y alguna miniatura descargada; 0,85–0,9 = dudosa (revisar a ojo).
«Útil nueva»: candidata del agente con triaje fachada/aérea, no duplicada, y cuya similitud máxima con las 46 es < 0,85."""
import sys, os, json, glob, numpy as np, torch
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, "..", "triaje")); sys.path.insert(0, os.path.join(AQUI, "..", "..", "curador"))
import triaje as T, recortar_laminas as R

UMBRAL, DUDA = 0.90, 0.85


def emb(im):
    M = T._modelo()
    with torch.no_grad():
        f = T._vec(M["m"].get_image_features(**M["p"](images=im.convert("RGB"), return_tensors="pt")))
    return (f / f.norm(dim=-1, keepdim=True))[0].numpy()


def main(out):
    et = json.load(open(os.path.join(AQUI, "..", "triaje", "etiquetas_F01_F46.json")))
    clase_F = {f: c for c, l in et.items() if not c.startswith("_") and isinstance(l, list) for f in l}
    F = R.miniaturas(); fk = sorted(F); EF = np.stack([emb(F[k]) for k in fk])
    cat = {c["id"]: c for c in json.load(open(f"{out}/catalogo.json"))}
    ids = sorted(os.path.basename(p)[:-4] for p in glob.glob(f"{out}/min/*.jpg"))
    EC = np.stack([emb(Image.open(f"{out}/min/{i}.jpg")) for i in ids])
    S = EF @ EC.T
    filas = []
    for a, k in enumerate(fk):
        j = int(S[a].argmax()); c = cat.get(ids[j], {})
        filas.append(dict(F=k, clase=clase_F.get(k, "ambigua/sin etiqueta"), sim=round(float(S[a, j]), 3), cand=ids[j], fuente=c.get("fuente"), pagina=c.get("pagina"),
                          estado="encontrada" if S[a, j] > UMBRAL else ("dudosa" if S[a, j] > DUDA else "no")))
    smax = S.max(0)
    nuevas = [dict(id=i, sim_max_46=round(float(smax[j]), 3), triaje=cat[i].get("triaje"), fuente=cat[i].get("fuente"), pagina=cat[i].get("pagina"))
              for j, i in enumerate(ids) if i in cat and cat[i].get("triaje") in ("fachada", "aerea") and not cat[i].get("duplicado_de") and smax[j] < DUDA]
    fotos_reales = [f for f in filas if f["clase"] not in ("maqueta_render", "mapa_satelite", "plano_dibujo")]
    res = dict(umbral=UMBRAL, dudosa=DUDA, miniaturas_agente=len(ids),
               encontradas_46=sum(f["estado"] == "encontrada" for f in filas), dudosas_46=sum(f["estado"] == "dudosa" for f in filas),
               fotos_reales=len(fotos_reales), encontradas_fotos_reales=sum(f["estado"] == "encontrada" for f in fotos_reales),
               utiles_nuevas_fachada_aerea=len(nuevas), detalle=filas, nuevas=nuevas)
    json.dump(res, open(f"{out}/evaluacion.json", "w"), ensure_ascii=False, indent=1)
    # lámina: cada F (izquierda) junto a su mejor candidata (derecha), con la similitud
    from PIL import ImageDraw
    t = 150; L = Image.new("RGB", (4 * 2 * t + 3 * 10, ((len(fk) - 1) // 4 + 1) * (t + 16)), "white"); d = ImageDraw.Draw(L)
    for a, f in enumerate(filas):
        x = (a % 4) * (2 * t + 10); y = (a // 4) * (t + 16)
        for k, im in enumerate((F[f["F"]], Image.open(f"{out}/min/{f['cand']}.jpg"))):
            im = im.copy(); im.thumbnail((t - 4, t - 4)); L.paste(im, (x + k * t + 2, y + 14))
        d.text((x + 2, y), f"{f['F']} {f['sim']:.3f} {f['estado']}", fill="red" if f["estado"] == "no" else "black")
    L.save(f"{out}/lamina_eval.jpg", quality=85)
    print(json.dumps({k: v for k, v in res.items() if k not in ("detalle", "nuevas")}, ensure_ascii=False))
    for f in filas: print(f["F"], f["clase"], f["sim"], f["estado"], f["fuente"])


if __name__ == "__main__":
    main(sys.argv[1])
